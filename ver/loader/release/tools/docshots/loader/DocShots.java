package loader;

import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;
import javax.swing.*;

/** Documentation screenshot harness: starts the Loader with a demo ini and paints windows to PNG. */
public class DocShots {
    static File out;

    static void shot(Component c, String name) throws Exception {
        SwingUtilities.invokeAndWait(() -> {
            try {
                Component root = (c instanceof RootPaneContainer) ? ((RootPaneContainer) c).getRootPane() : c;
                int w = root.getWidth(), h = root.getHeight();
                double s = 2.0;
                BufferedImage img = new BufferedImage((int) (w * s), (int) (h * s), BufferedImage.TYPE_INT_RGB);
                Graphics2D g = img.createGraphics();
                g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
                g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
                g.scale(s, s);
                root.printAll(g);
                g.dispose();
                ImageIO.write(img, "png", new File(out, name + ".png"));
            } catch (Exception e) { e.printStackTrace(); }
        });
    }

    static void edt(Runnable r) throws Exception { SwingUtilities.invokeAndWait(r); Thread.sleep(700); }

    public static void main(String[] a) throws Exception {
        out = new File(a[1]);
        String demoDir = a[2];
        new Thread(() -> { try { Master.main(new String[]{a[0]}); } catch (Exception e) { e.printStackTrace(); } }).start();
        for (int i = 0; i < 120 && (Master.winMain == null || !Master.winMain.isShowing()); i++) Thread.sleep(500);
        Thread.sleep(4000);
        final MainDialog w = Master.winMain;
        edt(() -> { w.setSize(1000, 1010); w.validate(); });
        edt(() -> {
            try {
                EditorTab tab = EditorTabManager.addTabForFile(demoDir, "FIR_Fire.ino");
                TheEditor.readFileIntoTab(tab, demoDir, "FIR_Fire.ino");
                tab.getTextArea().setCaretPosition(0);
                EditorTabManager.syncActiveTabToMaster();
                MainDialogSetup.updateTitleBar();
            } catch (Exception e) { e.printStackTrace(); }
        });
        Thread.sleep(1500);
        edt(() -> {
            for (EditorTab et : new java.util.ArrayList<>(EditorTabManager.getAllTabs()))
                if (et.isEditorTab() && !"FIR_Fire.ino".equals(et.getFilename())) EditorTabManager.closeTab(et);
            w.SystemOutPane.setText("");
            w.jSplitPane1.setDividerLocation(w.jSplitPane1.getHeight() - 100);
        });
        Thread.sleep(1000);
        String[] names = {"ui_editor", "ui_upload", "ui_settings"};
        for (int i = 0; i < w.MasterTab.getTabCount(); i++) {
            final int k = i;
            edt(() -> w.MasterTab.setSelectedIndex(k));
            String title = w.MasterTab.getTitleAt(i);
            String n = i < names.length ? names[i] : "ui_" + title.split(" ")[0].toLowerCase();
            edt(() -> w.SystemOutPane.setText(""));
            shot(w, n);
        }
        // Dialogs
        edt(() -> w.MasterTab.setSelectedIndex(0));
        final JDialog[] bm = new JDialog[1];
        edt(() -> { bm[0] = new BoardManager(w); bm[0].pack(); bm[0].setSize(720, 600); bm[0].validate(); });
        shot(bm[0], "ui_board_manager");
        edt(() -> bm[0].dispose());
        final JFrame[] fr = new JFrame[1];
        edt(() -> { fr[0] = new findReplace(); fr[0].pack(); fr[0].setVisible(true); });
        Thread.sleep(800);
        shot(fr[0], "ui_find_replace");
        edt(() -> fr[0].dispose());
        edt(() -> { try { Term.launchNet(); } catch (Exception e) { e.printStackTrace(); } });
        Thread.sleep(1500);
        if (Master.myTerminal != null) { edt(() -> { Master.myTerminal.setSize(820, 520); Master.myTerminal.validate(); }); shot(Master.myTerminal, "ui_tcp_terminal"); edt(() -> Master.myTerminal.setVisible(false)); }
        final JDialog[] cd = new JDialog[1];
        edt(() -> {
            try {
                Class<?> k = Class.forName("loader.LoggingConsent$ConsentDialog");
                java.lang.reflect.Constructor<?> ctor = k.getDeclaredConstructor(Window.class);
                ctor.setAccessible(true);
                cd[0] = (JDialog) ctor.newInstance(w);
            } catch (Exception e) { e.printStackTrace(); }
        });
        if (cd[0] != null) { shot(cd[0], "ui_logging_consent"); edt(() -> cd[0].dispose()); }
        final JFrame[] ab = new JFrame[1];
        edt(() -> { try { Object o = new About(); if (o instanceof Window) { ((Window) o).pack(); ((Window) o).setVisible(true); ab[0] = (o instanceof JFrame) ? (JFrame) o : null; } } catch (Exception e) { e.printStackTrace(); } });
        Thread.sleep(800);
        if (ab[0] != null) { shot(ab[0], "ui_about"); edt(() -> ab[0].dispose()); }
        Runtime.getRuntime().halt(0);
    }
}
