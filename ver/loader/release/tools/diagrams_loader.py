"""Draw the documentation diagrams for the SimStack Loader (Technical Manual + User Guide).

    python "%USERPROFILE%\\.claude\\skills\\simstack-docs\\scripts\\build_docs.py" docs.manifest.json --diagrams

Writes docs/img/<name>.svg and docs/img/<name>.png (2x, headless Edge). The drawing kit is the
shared house kit svgkit.py from the simstack-docs skill; this file only holds the drawings.
Edit the drawing functions below, never the output files.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.expanduser("~"), ".claude", "skills", "simstack-docs", "scripts"))
from svgkit import COLOR, Svg, render  # noqa: E402  (shared house kit)

PROJ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(PROJ, "docs", "img")

BLUE, GREEN, AMBER, GREY, RED, PURPLE = (COLOR["lv"], COLOR["ctl"], COLOR["pwr"], COLOR["gnd"],
                                         COLOR["hv"], COLOR["media"])


# ----------------------------------------------------------------------------- system context
def system_context():
    s = Svg(1400, 760, "SimStack Loader - what it talks to")
    s.box(520, 300, 300, 130, "SimStack Loader", ["editor, compile client,", "uploader, terminals"], "ctl", 17)
    s.box(40, 320, 170, 90, "You", ["sketch author"], "gnd")
    s.box(40, 80, 360, 90, "Compile server (NetBuilder)", ["build.simulatorsolutions.com.au", "TCP 7444, fallback build2"], "off")
    s.box(460, 80, 270, 90, "Aggregator", ["central logging", "HTTPS POST /events"], "off")
    s.box(790, 80, 290, 90, "Update server", ["version file", "signed update manifest"], "off")
    s.box(1110, 290, 260, 80, "Git remote", ["GitHub / Azure DevOps"], "off")
    s.box(1110, 400, 260, 80, "Anthropic API", ["Claude AI assistant"], "off")
    s.box(300, 600, 290, 90, "SimStack Switch", ["netServer : netPort", "(default 127.0.0.1 : 10748)"], "off")
    s.box(800, 600, 330, 100, "SimStack board", ["Foundation, Digital,", "SimStepper, ARINC"], "lv")

    s.arrow([(210, 365), (520, 365)], GREY, "edit, compile, upload", (365, 355))
    s.arrow([(560, 300), (560, 240), (220, 240), (220, 170)], GREEN, "sketch out, .hex back", (390, 232), both=True)
    s.arrow([(620, 300), (620, 170)], GREY, "events (with consent)", (630, 250), dashed=True, lanchor="start")
    s.arrow([(780, 300), (780, 230), (935, 230), (935, 170)], GREY, "version check, update", (850, 222), dashed=True)
    s.arrow([(820, 330), (1110, 330)], GREY, "pull / commit / push (optional)", (965, 322), dashed=True, both=True)
    s.arrow([(820, 420), (1110, 420)], GREY, "chat (optional)", (965, 412), dashed=True, both=True)
    s.arrow([(580, 430), (580, 540), (445, 540), (445, 600)], BLUE, "TCP: reboot request", (512, 532))
    s.arrow([(590, 645), (800, 645)], BLUE, "reset board", (695, 637))
    s.arrow([(700, 430), (700, 560), (880, 560), (880, 600)], AMBER, "USB: firmware", (790, 552), width=3)
    s.arrow([(780, 430), (780, 500), (1050, 500), (1050, 600)], BLUE, "network: TFTP firmware, telnet terminal", (915, 492))
    s.legend(40, 470, [("ctl", "The Loader"), ("off", "External service or equipment"),
                       ("lv", "SimStack hardware"), ("gnd", "People")])
    return s


# ----------------------------------------------------------------------------- compile protocol
def compile_sequence():
    s = Svg(1100, 820, "Compile - the conversation with the build server")
    L, R = 260, 820
    s.box(L - 130, 70, 260, 60, "Loader (CompileClient)", [], "ctl")
    s.box(R - 130, 70, 260, 60, "Compile server", [], "off")
    s.line([(L, 130), (L, 790)], GREY, 2, dashed=True)
    s.line([(R, 130), (R, 790)], GREY, 2, dashed=True)

    def to_server(y, text, dashed=False, color=GREEN):
        s.arrow([(L, y), (R, y)], color, text, ((L + R) / 2, y - 8), dashed=dashed)

    def to_loader(y, text, dashed=False):
        s.arrow([(R, y), (L, y)], BLUE, text, ((L + R) / 2, y - 8), dashed=dashed)

    to_server(180, "CUST:<customer email>")
    to_server(230, "BOARDTYPE:<board name>   (when a board is selected)")
    to_server(280, "SEND:<file>:<size>")
    to_loader(330, "SENDOK")
    to_server(380, "<size> bytes: dictionary block + flattened sketch")
    s.box(R - 120, 405, 240, 50, "compiles the sketch", [], "off", 13)
    to_loader(490, "MESSAGE: ...  (compiler output, flash and RAM use)")
    to_loader(540, "SEND:<name>:<size>   (a name that starts with ERROR is a log)")
    to_server(590, "SENDOK")
    to_loader(640, "<size> bytes: the .hex, saved in hex\\")
    to_server(720, "ABORT   (only if you press Cancel)", dashed=True, color=RED)
    s.text(L - 20, 765, "The Loader then closes the socket.", 13, "end", "400", GREY, italic=True)
    return s


# ----------------------------------------------------------------------------- library embedding
def library_embedding():
    s = Svg(1300, 720, "Library embedding - many local files become one source")
    s.text(230, 80, "Files on disk (sketch folder)", 15, "middle", "700", BLUE)
    s.box(40, 100, 380, 90, "Panel.ino", ['#includelocal "foo.h"', "#include <SimStack.h>  (server library)"], "lv")
    s.box(40, 230, 180, 80, "inc\\foo.h", ['#include "bar.h"'], "lv")
    s.box(240, 230, 180, 80, "src\\foo.cpp", ["implementation"], "lv")
    s.box(40, 350, 180, 80, "bar.h", ["header"], "lv")
    s.box(240, 350, 180, 80, "bar.cpp", ["implementation"], "lv")
    s.box(40, 480, 380, 80, "Data dictionary (CSV)", ["only when Use Dictionary is on"], "pwr")

    s.text(950, 80, "What the compile server receives (one file)", 15, "middle", "700", GREEN)
    s.region(700, 95, 500, 600, "", "ctl")
    rows = [("pwr", "1  Dictionary block", "uint16_t name=value; lines"),
            ("lv", "2  Panel.ino, up to the directive", ""),
            ("lv", "3  foo.h, inlined here", ""),
            ("lv", "4  bar.h, inlined (reached from foo.h)", ""),
            ("lv", "5  Rest of Panel.ino", ""),
            ("lv", "6  foo.cpp, appended", ""),
            ("lv", "7  bar.cpp, appended", "")]
    y = 120
    ys = []
    for kind, title, sub in rows:
        s.box(730, y, 440, 64, title, [sub] if sub else [], kind, 14)
        ys.append(y + 32)
        y += 80
    s.arrow([(420, 525), (600, 525), (600, ys[0]), (730, ys[0])], AMBER, "prepended on the wire", (520, 517))
    s.arrow([(420, 145), (560, 145), (560, ys[1]), (730, ys[1])], BLUE)
    s.arrow([(130, 230), (130, 210), (520, 210), (520, ys[2]), (730, ys[2])], BLUE)
    s.arrow([(130, 430), (130, 455), (660, 455), (660, ys[3]), (730, ys[3])], BLUE)
    s.arrow([(330, 310), (330, 330), (640, 330), (640, ys[5]), (730, ys[5])], BLUE)
    s.arrow([(330, 430), (330, 445), (680, 445), (680, ys[6]), (730, ys[6])], BLUE)
    s.lines(40, 610, ["Headers go where they are referenced; implementations go after the sketch body,",
                      "so every declaration comes before every definition. Each file is embedded once."], 13)
    return s


# ----------------------------------------------------------------------------- USB upload
def usb_upload():
    s = Svg(1300, 600, "USB upload - the board entry chooses the tool")
    s.terminal(40, 90, 230, 56, "USB Upload (F5)", "gnd")
    s.box(330, 80, 300, 76, "Read the active board", ["boardtype.json -> uploadType"], "pwr")
    s.arrow([(270, 118), (330, 118)], GREY)
    s.diamond(810, 118, 250, 110, ["uploadType?"], "ctl", 14)
    s.arrow([(630, 118), (685, 118)], GREY)
    cols = [(40, "avrdude", ["AVR boards", "Foundation v1-v4, Digital v1", "-p mcu  -c bootloader  -b baud"]),
            (350, "bossac", ["SAMD boards", "SimStepper v1.0", "1200-bps touch, .hex -> .bin"]),
            (660, "dfu-util", ["STM32 boards", "Foundation v6+", "touch into DFU, .hex -> .bin"]),
            (970, "cli", ["any command-line tool", "ARINC v3 (Teensy 4.1)", "args with {file} {mcu} {port}"])]
    for x, title, ls in cols:
        s.box(x, 300, 290, 120, title, ls, "lv")
        s.arrow([(810, 173), (810, 230), (x + 145, 230), (x + 145, 300)], GREEN)
    s.box(330, 480, 640, 76, "Board is flashed over its USB cable", ["status bar shows progress; Cancel stops the tool"], "lv")
    for x, _, _ in cols:
        s.line([(x + 145, 420), (x + 145, 450)], GREY)
    s.line([(185, 450), (1115, 450)], GREY)
    s.arrow([(650, 450), (650, 480)], GREY)
    return s


# ----------------------------------------------------------------------------- network upload
def network_upload():
    s = Svg(1300, 820, "Network upload - how the board is reset and flashed")
    s.terminal(510, 70, 280, 56, "Network Upload (F7)", "gnd")
    s.diamond(650, 210, 330, 110, ["Board supports", "network upload?"], "ctl")
    s.arrow([(650, 126), (650, 155)], GREY)
    s.box(1000, 175, 260, 70, "Stopped", ["flash this board by USB"], "hv")
    s.arrow([(815, 210), (1000, 210)], RED, "no", (900, 202))
    s.diamond(650, 380, 330, 110, ["TCP/IP Terminal", "open?"], "ctl")
    s.arrow([(650, 265), (650, 325)], GREEN, "yes", (670, 300), lanchor="start")
    s.box(1000, 345, 260, 70, "Reset by terminal", ["sends r over telnet (23)"], "lv")
    s.arrow([(815, 380), (1000, 380)], GREEN, "yes", (900, 372))
    s.diamond(650, 550, 330, 110, ["Skip SimStack", "Switch ticked?"], "ctl")
    s.arrow([(650, 435), (650, 495)], GREEN, "no", (670, 470), lanchor="start")
    s.box(1000, 515, 260, 70, "No reset sent", ["reset the board by hand"], "pwr")
    s.arrow([(815, 550), (1000, 550)], GREEN, "yes", (900, 542))
    s.box(40, 515, 330, 70, "Reset through the Switch", ["addon=SSX;<id>;;;RST"], "lv")
    s.arrow([(485, 550), (370, 550)], GREEN, "no", (430, 542))
    s.box(330, 700, 640, 80, "Convert .hex -> .bin (objcopy), then TFTP", ["to the Target SimStack IP, UDP port 69"], "lv")
    s.arrow([(205, 585), (205, 740), (330, 740)], BLUE)
    s.arrow([(1130, 585), (1130, 740), (970, 740)], BLUE)
    s.arrow([(1260, 380), (1285, 380), (1285, 760), (970, 760)], BLUE)
    return s


# ----------------------------------------------------------------------------- startup
def startup():
    s = Svg(1300, 620, "Start-up - what happens before the window appears")
    steps = [("ctl", "1  --helper?", ["run the self-update", "helper and stop"]),
             ("lv", "2  Splash", ["error handlers set"]),
             ("pwr", "3  Settings", ["Loader.ini (or the", "file named on the", "command line)"]),
             ("pwr", "4  Keywords", ["keywords.json"]),
             ("lv", "5  Optional parts", ["dictionary, Git,", "Claude AI"]),
             ("lv", "6  Ports and editor", ["COM ports, tabs,", "UI theme"]),
             ("ctl", "7  Main window", ["shown"]),
             ("ctl", "8  Logging consent", ["asks once if", "logging is on"]),
             ("off", "9  Version check", ["only if logging and", "Enable Updates are on"])]
    x0, y0, w, h, gx, gy = 40, 90, 225, 120, 25, 140
    pos = []
    for i, (kind, title, ls) in enumerate(steps):
        r, c = divmod(i, 5)
        x, y = x0 + c * (w + gx), y0 + r * (h + gy)
        s.box(x, y, w, h, title, ls, kind, 14)
        pos.append((x, y))
    for i in range(len(pos) - 1):
        (xa, ya), (xb, yb) = pos[i], pos[i + 1]
        if ya == yb:
            s.arrow([(xa + w, ya + h / 2), (xb, yb + h / 2)], GREY)
        else:
            s.arrow([(xa + w / 2, ya + h), (xa + w / 2, ya + h + 70), (xb + w / 2, ya + h + 70), (xb + w / 2, yb)], GREY)
    s.lines(40, 560, ["After the window appears: the COM-port scan output (arp -a) is printed, and the active Git",
                      "repository is pulled in the background when Pull on Start is set."], 13)
    return s


# ----------------------------------------------------------------------------- Claude prompt
def claude_prompt():
    s = Svg(1000, 700, "Claude AI - how the system prompt is built")
    rows = [("ctl", "1  Always loaded", "overview.md, reviewing_code.md, simstack_index.md"),
            ("pwr", "2  Active board", "the board's entry from hardware\\boards.json"),
            ("pwr", "3  Data dictionary", "NAME (Type) - Units - Notes, when Use Dictionary is on"),
            ("lv", "4  Local includes", "names from #includelocal lines (not the file contents)"),
            ("lv", "5  Matched entries", "files whose triggers match the code or your question,"),
            ("lv", "", "plus the API section of each class the sketch uses"),
            ("lv", "6  Your code", "the active tab, or all open tabs"),
            ("off", "7  On request", "console output, Git history or diff, when you ask about them")]
    y = 80
    for kind, title, text in rows:
        if title:
            s.box(60, y, 260, 56, title, [], kind, 14)
            s.text(350, y + 34, text, 14, "start", "400", COLOR["sub"])
            y += 70
        else:
            s.text(350, y - 70 + 54, text, 14, "start", "400", COLOR["sub"])
    s.arrow([(950, 90), (950, y - 20)], GREY, "", None)
    s.text(930, (90 + y) / 2, "order", 13, "end", "500", GREY)
    s.lines(60, y + 30, ["The library lives in simstack_context\\ beside Loader.jar. Weight decides what is dropped",
                         "first when the prompt nears its budget (about 60 000 tokens)."], 13)
    return s


# ----------------------------------------------------------------------------- self-update
def self_update():
    s = Svg(1350, 430, "Self-update - how a new version is installed")
    steps = [("ctl", "1  Ask", ["New Version Available:", "Download & Update"]),
             ("lv", "2  Hand over", ["copy the jar to", "<jar>-updater.jar,", "start it, then exit"]),
             ("off", "3  Manifest", ["download manifest.txt", "and manifest.sig"]),
             ("hv", "4  Verify", ["signature checked against", "the embedded certificate"]),
             ("off", "5  Download", ["each file into .update_tmp\\", "SHA-256 checked"]),
             ("lv", "6  Replace", ["move files into the", "install folder"]),
             ("ctl", "7  Restart", ["relaunch Loader.jar;", "leftover helper deleted"])]
    w, h = 170, 130
    for i, (kind, title, ls) in enumerate(steps):
        x = 30 + i * (w + 13)
        s.box(x, 110, w, h, title, ls, kind, 14, 11.5)
        if i:
            s.arrow([(x - 13, 175), (x, 175)], GREY)
    s.lines(30, 300, ["The helper waits for the old Loader process to end before it touches any file.",
                      "A failed signature or hash check stops the update and leaves the installed files as they were.",
                      "A missing manifest.sig, or a file listed without a hash, also stops the update."], 14)
    return s


def main():
    for name, fn in [("system_context", system_context), ("compile_sequence", compile_sequence),
                     ("library_embedding", library_embedding), ("usb_upload", usb_upload),
                     ("network_upload", network_upload), ("startup", startup),
                     ("claude_prompt", claude_prompt), ("self_update", self_update)]:
        render(name, fn(), OUT)


if __name__ == "__main__":
    main()
