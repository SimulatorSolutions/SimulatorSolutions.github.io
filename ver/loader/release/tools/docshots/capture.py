r"""Re-capture the User Guide screenshots (docs/img/ui_*.png) from the running Loader.

    python tools/docshots/capture.py [--classes <compiled dir>]

Starts the Loader from build/classes (so build it in NetBeans first) with a throw-away demo settings
file, paints each main tab and the main dialogs to PNG at 2x via loader.DocShots, and copies them
into docs/img. The demo settings hold no personal data, turn logging and update checks off, and the
console is cleared before each shot (it would otherwise show `arp -a` output).

Needs JDK 22 (javac/java). Edit DocShots.java to add or change shots, never the PNGs.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, "..", ".."))
JDK = os.environ.get("JAVA_HOME", r"C:\Program Files\Java\jdk-22")
JAVAC, JAVA = os.path.join(JDK, "bin", "javac"), os.path.join(JDK, "bin", "java")
INI = "_docshots.ini"                       # the Loader resolves the ini name against its working dir

DEMO_INI = """#Loader demo settings for documentation screenshots
userID=user@domain.com.au
hostName=build.simulatorsolutions.com.au
portNumber=7444
netServer=127.0.0.1
netPort=10748
boardIP=192.168.1.128
boardType=Foundation v6+
commPort=-
themedir=./themes/
themefile=default.xml
themeStyle=0
guifont=Consolas
fontSize=12
Winx=40
Winy=40
Winsizex=1000
Winsizey=1010
basedir={demo}
useDictionary=true
datadir={demo}
dataDictionary=Sample_Dictionary.csv
enableGit=false
enableClaudeAI=true
aggregatorUrl=https://aggregator.simulatorsolutions.com.au/events
aggregatorEnabled=false
aggregatorConsent=declined
vercheck=false
"""


def main():
    demo = HERE.replace("\\", "/") + "/"
    # --classes <dir> uses another compiled tree (e.g. a scratch javac output) instead of build/classes;
    # resources (icons) still come from build/classes.
    classes = sys.argv[sys.argv.index("--classes") + 1] if "--classes" in sys.argv else None
    parts = ([classes] if classes else []) + [os.path.join(PROJ, "build", "classes"), os.path.join(PROJ, "dist", "lib", "*")]
    cp_build = os.pathsep.join(parts)
    tmp = tempfile.mkdtemp()
    out = os.path.join(tmp, "out")
    os.makedirs(out)
    try:
        subprocess.run([JAVAC, "-d", tmp, "-cp", cp_build, os.path.join(HERE, "loader", "DocShots.java")], check=True)
        with open(os.path.join(PROJ, INI), "w", encoding="utf8") as f:
            f.write(DEMO_INI.format(demo=demo))
        subprocess.run([JAVA, "-cp", tmp + os.pathsep + cp_build, "loader.DocShots", INI, out, demo],
                       cwd=PROJ, timeout=180, capture_output=True)
        shots = glob.glob(os.path.join(out, "ui_*.png"))
        if not shots:
            sys.exit("no screenshots were produced")
        for s in shots:
            shutil.copy(s, os.path.join(PROJ, "docs", "img"))
            print("  " + os.path.basename(s))
    finally:
        if os.path.exists(os.path.join(PROJ, INI)):
            os.remove(os.path.join(PROJ, INI))
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
