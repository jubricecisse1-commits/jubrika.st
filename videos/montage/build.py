#!/usr/bin/env python3
"""Generates the HyperFrames project for the Claude ads edit.

Run from this folder:  python3 build.py
Edits to timing/copy go here; the HTML in index.html and compositions/ is regenerated.
"""
import json, os, re, html

W, H = 1080, 1920
AROLL_DUR = 82.2
END_START, DUR = 81.75, 86.2
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/compositions", exist_ok=True)

# ---------------------------------------------------------------- palette / shared css
FONT = "Inter, sans-serif"
SHARED = """
    #root { position:absolute; inset:0; overflow:hidden; font-family:Inter, sans-serif; color:#fff; }
    #root .stage { position:absolute; inset:0; }
    #root .world { position:absolute; inset:0;
      background:
        radial-gradient(90% 55% at 50% 108%, #4f6dff 0%, rgba(79,109,255,0) 60%),
        radial-gradient(70% 40% at 15% 20%, rgba(98,126,255,.35) 0%, rgba(98,126,255,0) 70%),
        linear-gradient(180deg, #070c36 0%, #0d1a7a 38%, #1b34c8 72%, #2a49e6 100%); }
    #root .streak { position:absolute; left:-300px; top:1240px; width:1700px; height:220px; border-radius:50%;
      background: radial-gradient(50% 50% at 50% 50%, rgba(170,185,255,.55) 0%, rgba(120,140,255,.18) 45%, rgba(120,140,255,0) 72%);
      filter: blur(18px); }
    #root .sphere { position:absolute; border-radius:50%;
      background: radial-gradient(circle at 34% 28%, #8ea4ff 0%, #4565ff 28%, #2140e0 55%, #12259a 80%, #0b1766 100%);
      box-shadow: 0 0 120px rgba(80,110,255,.45); }
    #root .glass { position:absolute; border-radius:34px;
      background: linear-gradient(160deg, rgba(255,255,255,.20), rgba(255,255,255,.06));
      border: 2px solid rgba(255,255,255,.34);
      box-shadow: 0 30px 80px rgba(3,8,50,.55), inset 0 1px 0 rgba(255,255,255,.45);
      backdrop-filter: blur(22px); }
    #root .frame { position:absolute; left:120px; width:768px; top:610px; height:432px; border-radius:34px; overflow:hidden;
      border: 2px solid rgba(214,224,255,.75);
      box-shadow: 0 0 0 10px rgba(255,255,255,.06), 0 40px 90px rgba(3,8,50,.65), 0 0 70px rgba(110,140,255,.55); background:#0b1250; }
    #root .frame video, #root .frame img { width:100%; height:100%; object-fit:cover; display:block; }
    #root .chip { position:absolute; display:flex; align-items:center; gap:16px; height:84px; padding:0 30px 0 18px;
      border-radius:999px; font-size:34px; font-weight:700; letter-spacing:-.2px; white-space:nowrap;
      background: linear-gradient(160deg, rgba(255,255,255,.22), rgba(255,255,255,.08));
      border: 2px solid rgba(255,255,255,.38); box-shadow: 0 18px 40px rgba(3,8,50,.45), inset 0 1px 0 rgba(255,255,255,.5);
      backdrop-filter: blur(18px); }
    #root .chip .ic { width:52px; height:52px; border-radius:14px; display:flex; align-items:center; justify-content:center; background:#fff; flex:none; overflow:hidden; }
    #root .chip .ic img { width:36px; height:36px; display:block; }
    #root .ok { color:#7CF29A; } #root .no { color:#FF7A7A; }
"""

def scene(sid, body, css, js, dur=None):
    return f"""<template>
  <style>
{SHARED}
{css}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""

# entrance / exit of a motion scene, on its .stage (never on the host clip)
def enter(sid, kind):
    s = f"#{sid}-stage"
    if kind == "blur":
        return f"    tl.fromTo('{s}',{{opacity:0,scale:1.07,filter:'blur(16px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.38,ease:'expo.out'}},0);\n"
    if kind == "iris":
        return f"    tl.fromTo('{s}',{{clipPath:'circle(0% at 50% 52%)'}},{{clipPath:'circle(140% at 50% 52%)',duration:.5,ease:'power3.inOut'}},0);\n"
    if kind == "whip":
        return f"    tl.fromTo('{s}',{{x:1080,filter:'blur(14px)'}},{{x:0,filter:'blur(0px)',duration:.34,ease:'expo.out'}},0);\n"
    if kind == "up":
        return f"    tl.fromTo('{s}',{{yPercent:100}},{{yPercent:0,duration:.42,ease:'expo.out'}},0);\n"
    raise ValueError(kind)

def leave(sid, dur, kind="blur"):
    s = f"#{sid}-stage"
    t = round(dur - 0.24, 3)
    if kind == "whip":
        return f"    tl.to('{s}',{{x:-1080,filter:'blur(14px)',duration:.22,ease:'power3.in'}},{t});\n"
    return f"    tl.to('{s}',{{opacity:0,scale:.96,filter:'blur(10px)',duration:.22,ease:'power3.in'}},{t});\n"

def world(sid, sphere=None):
    sp = ""
    if sphere:
        x, y, d = sphere
        sp = f'<div id="{sid}-sphere" class="sphere" style="left:{x}px;top:{y}px;width:{d}px;height:{d}px"></div>'
    return f'<div class="world"></div><div id="{sid}-streak" class="streak"></div>{sp}'

def streak_js(sid, dur):
    return f"    tl.fromTo('#{sid}-streak',{{x:-260}},{{x:260,duration:{dur},ease:'none'}},0);\n"

def vid(vid_id, src, dur, media_start=0, rate=None):
    r = f' data-playback-rate="{rate}"' if rate else ""
    return (f'<video id="{vid_id}" class="clip" data-start="0" data-duration="{dur}" data-media-start="{media_start}"{r} '
            f'data-track-index="0" muted playsinline src="{src}"></video>')

ICON = {
    "claude": "assets/brand/claude-color.svg",
    "meta": "assets/brand/meta-color.svg",
    "facebook": "assets/brand/si-facebook.svg",
    "windows": "assets/brand/Windows_logo_-_2021.svg",
    "apple": "assets/brand/Apple_logo_black.svg",
    "chrome": "assets/brand/si-googlechrome.svg",
    "tiktok": "assets/brand/si-tiktok.svg",
}

scenes = {}   # sid -> (start, dur, html, lane, kind)

def add(sid, start, end, body, css, js, lane=1):
    dur = round(end - start, 3)
    scenes[sid] = (round(start, 3), dur, scene(sid, body, css, js(dur) if callable(js) else js), lane)

# ---------------------------------------------------------------- M1 : Claude logo
def m_claude():
    sid = "mclaude"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid, (190, 640, 700))}
      <div id="{sid}-glow"></div>
      <img id="{sid}-star" src="{ICON['claude']}" alt="Claude"/>
      <div id="{sid}-wordwrap"><img id="{sid}-word" src="assets/brand/claude-text-white.svg" alt="Claude"/></div>
    </div>"""
    css = f"""    #{sid}-glow {{ position:absolute; left:240px; top:690px; width:600px; height:600px; border-radius:50%;
      background: radial-gradient(circle, rgba(255,190,160,.55) 0%, rgba(217,119,87,.25) 35%, rgba(217,119,87,0) 70%); }}
    #{sid}-star {{ position:absolute; left:400px; top:760px; width:280px; height:280px; }}
    #{sid}-wordwrap {{ position:absolute; left:250px; top:1062px; width:580px; height:150px; overflow:hidden; }}
    #{sid}-word {{ width:580px; height:143px; display:block; }}"""
    def js(d):
        return (enter(sid, "blur") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-star',{{scale:.2,rotation:-120,opacity:0}},{{scale:1,rotation:0,opacity:1,duration:.7,ease:'expo.out'}},.12);\n"
            f"    tl.fromTo('#{sid}-glow',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.8,ease:'power2.out'}},.12);\n"
            f"    tl.fromTo('#{sid}-word',{{clipPath:'inset(0 100% 0 0)',x:-20}},{{clipPath:'inset(0 0% 0 0)',x:0,duration:.55,ease:'power3.out'}},.3);\n"
            f"    tl.fromTo('#{sid}-sphere',{{rotation:0}},{{rotation:20,duration:{d},ease:'none'}},0);\n"
            + leave(sid, d))
    add(sid, 3.86, 5.86, body, css, js)

# ---------------------------------------------------------------- M2 : PC only
def m_pc():
    sid = "mpc"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid)}
      <div id="{sid}-frame" class="frame">{vid(sid+'-v', 'assets/media/laptop.mp4', 4.4, 1.0)}</div>
      <div id="{sid}-c1" class="chip" style="left:150px;top:1062px"><span class="ic"><img src="{ICON['windows']}" alt=""/></span><span class="ic"><img src="{ICON['apple']}" alt=""/></span>Ordinateur <span class="ok">✓</span></div>
      <div id="{sid}-c2" class="chip" style="left:150px;top:1156px"><span id="{sid}-c2t">Téléphone</span> <span class="no">✕</span></div>
    </div>"""
    css = f"""    #{sid}-c2t {{ position:relative; }}
    #{sid}-strike {{ }}"""
    def js(d):
        return (enter(sid, "iris") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-frame',{{y:40,scale:.94}},{{y:0,scale:1,duration:.6,ease:'expo.out'}},.05);\n"
            f"    tl.fromTo('#{sid}-c1',{{opacity:0,y:30,scale:.9}},{{opacity:1,y:0,scale:1,duration:.45,ease:'back.out(1.4)'}},.12);\n"
            f"    tl.fromTo('#{sid}-c2',{{opacity:0,y:30,scale:.9}},{{opacity:1,y:0,scale:1,duration:.45,ease:'back.out(1.4)'}},{13.5-9.95:.2f});\n"
            f"    tl.fromTo('#{sid}-c2',{{x:0}},{{x:-14,duration:.06,ease:'none',yoyo:true,repeat:3}},{13.85-9.95:.2f});\n"
            + leave(sid, d))
    add(sid, 9.95, 14.36, body, css, js)

# ---------------------------------------------------------------- M3 : app, not browser
def m_app():
    sid = "mapp"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid, (230, 700, 620))}
      <div id="{sid}-t1" class="glass" style="left:150px;top:640px;width:330px;height:400px"></div>
      <img id="{sid}-icon" src="assets/claude/app-icon.png" alt="Claude app"/>
      <div id="{sid}-l1" class="lbl" style="left:150px;top:930px;width:330px">Application<br/><b>Claude</b> <span class="ok">✓</span></div>
      <div id="{sid}-t2" class="glass" style="left:540px;top:640px;width:330px;height:400px"></div>
      <img id="{sid}-chrome" src="assets/brand/chrome-white.svg" alt="Navigateur"/>
      <div id="{sid}-l2" class="lbl" style="left:540px;top:930px;width:330px">Navigateur<br/><b>web</b> <span class="no">✕</span></div>
      <div id="{sid}-x"></div>
    </div>"""
    css = f"""    #{sid}-icon {{ position:absolute; left:225px; top:700px; width:180px; height:180px; border-radius:42px; box-shadow:0 18px 40px rgba(0,0,0,.35); }}
    #{sid}-chrome {{ position:absolute; left:635px; top:710px; width:140px; height:140px; opacity:.95; }}
    #root .lbl {{ position:absolute; text-align:center; font-size:34px; line-height:1.15; font-weight:500; }}
    #root .lbl b {{ font-weight:800; }}
    #{sid}-x {{ position:absolute; left:560px; top:832px; width:290px; height:8px; border-radius:8px; background:#FF7A7A; transform-origin:left center; rotate:-28deg; box-shadow:0 0 18px rgba(255,122,122,.8); }}"""
    def js(d):
        b = 27.44 - 24.9
        return (enter(sid, "whip") + streak_js(sid, d) +
            f"    tl.fromTo(['#{sid}-t1','#{sid}-icon','#{sid}-l1'],{{opacity:0,y:50}},{{opacity:1,y:0,duration:.5,ease:'expo.out',stagger:.06}},.15);\n"
            f"    tl.fromTo(['#{sid}-t2','#{sid}-chrome','#{sid}-l2'],{{opacity:0,y:50}},{{opacity:1,y:0,duration:.5,ease:'expo.out',stagger:.06}},{b:.2f});\n"
            f"    tl.fromTo('#{sid}-x',{{scaleX:0}},{{scaleX:1,duration:.22,ease:'power3.out'}},{b+.55:.2f});\n"
            f"    tl.to(['#{sid}-t2','#{sid}-chrome','#{sid}-l2'],{{opacity:.38,duration:.3,ease:'power2.out'}},{b+.7:.2f});\n"
            f"    tl.fromTo('#{sid}-t1',{{boxShadow:'0 30px 80px rgba(3,8,50,.55), 0 0 0 rgba(255,160,120,0)'}},{{boxShadow:'0 30px 80px rgba(3,8,50,.55), 0 0 70px rgba(255,160,120,.75)',duration:.4,ease:'power2.out'}},{29.3-24.9:.2f});\n"
            + leave(sid, d))
    add(sid, 24.9, 30.16, body, css, js)

# ---------------------------------------------------------------- M4 : new session
def m_session():
    sid = "msess"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid)}
      <div id="{sid}-frame" class="frame">{vid(sid+'-v', 'assets/media/cowork-toggle.mp4', 2.46, 0.6)}</div>
      <div id="{sid}-c1" class="chip" style="left:150px;top:1062px"><span class="ic"><img src="{ICON['claude']}" alt=""/></span>+ Nouvelle session</div>
      <div id="{sid}-c2" class="chip imp" style="left:540px;top:1156px">Important</div>
    </div>"""
    css = f"""    #root .imp {{ background: linear-gradient(160deg, #e48a6a, #c9623f); border-color: rgba(255,220,205,.8); box-shadow: 0 0 40px rgba(217,119,87,.7); padding:0 30px; }}"""
    def js(d):
        return (enter(sid, "blur") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-c1',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:'expo.out'}},{33.76-33.3:.2f});\n"
            f"    tl.fromTo('#{sid}-c2',{{opacity:0,scale:.6}},{{opacity:1,scale:1,duration:.4,ease:'back.out(1.6)'}},{34.86-33.3:.2f});\n"
            + leave(sid, d, "whip"))
    add(sid, 33.3, 35.76, body, css, js)

# ---------------------------------------------------------------- M5 : prompt
def m_prompt():
    sid = "mprompt"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid, (520, 540, 760))}
      <div id="{sid}-frame" class="frame">{vid(sid+'-v', 'assets/media/prompt.mp4', 7.62, 0.0, 0.85)}</div>
      <div id="{sid}-c1" class="chip" style="left:130px;top:1062px"><span class="ic"><img src="{ICON['meta']}" alt=""/></span>Lancement de campagnes</div>
      <div id="{sid}-c2" class="chip" style="left:250px;top:1156px"><span class="ic"><img src="{ICON['claude']}" alt=""/></span>Analyse du compte</div>
    </div>"""
    def js(d):
        return (enter(sid, "up") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-sphere',{{x:0}},{{x:-120,duration:{d},ease:'none'}},0);\n"
            f"    tl.fromTo('#{sid}-c1',{{opacity:0,x:-60,filter:'blur(8px)'}},{{opacity:1,x:0,filter:'blur(0px)',duration:.45,ease:'expo.out'}},{41.74-38.0:.2f});\n"
            f"    tl.fromTo('#{sid}-c2',{{opacity:0,x:60,filter:'blur(8px)'}},{{opacity:1,x:0,filter:'blur(0px)',duration:.45,ease:'expo.out'}},{43.08-38.0:.2f});\n"
            + leave(sid, d))
    add(sid, 38.0, 45.62, body, "", js)

# ---------------------------------------------------------------- M6 : Facebook connection
def m_fb():
    sid = "mfb"
    dots = "".join(f'<div class="dot" id="{sid}-d{i}"></div>' for i in range(5))
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid, (260, 600, 560))}
      <div id="{sid}-a" class="glass tile" style="left:130px;top:700px"><img src="{ICON['claude']}" alt="Claude" style="width:150px;height:150px"/></div>
      <div id="{sid}-line"></div>{dots}
      <div id="{sid}-b" class="glass tile" style="left:650px;top:700px"><img src="assets/brand/Facebook_Logo_2023.png" alt="Facebook" style="width:170px;height:170px"/></div>
      <div id="{sid}-c1" class="chip" style="left:170px;top:1110px"><span class="ic"><img src="{ICON['meta']}" alt=""/></span>Connexion à ton compte</div>
    </div>"""
    css = f"""    #root .tile {{ width:300px; height:300px; display:flex; align-items:center; justify-content:center; }}
    #{sid}-line {{ position:absolute; left:430px; top:848px; width:220px; height:4px; border-radius:4px; background:linear-gradient(90deg,rgba(255,255,255,.2),rgba(255,255,255,.7),rgba(255,255,255,.2)); transform-origin:left center; }}
    #root .dot {{ position:absolute; left:430px; top:840px; width:20px; height:20px; border-radius:50%; background:#fff; box-shadow:0 0 16px #9fb4ff; opacity:0; }}"""
    def js(d):
        s = (enter(sid, "iris") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-a',{{opacity:0,x:-80,scale:.9}},{{opacity:1,x:0,scale:1,duration:.55,ease:'expo.out'}},.1);\n"
            f"    tl.fromTo('#{sid}-line',{{scaleX:0}},{{scaleX:1,duration:.5,ease:'power2.inOut'}},.5);\n"
            f"    tl.fromTo('#{sid}-b',{{opacity:0,x:80,scale:.9}},{{opacity:1,x:0,scale:1,duration:.55,ease:'expo.out'}},{49.74-48.3:.2f});\n"
            f"    tl.fromTo('#{sid}-b',{{boxShadow:'0 30px 80px rgba(3,8,50,.55)'}},{{boxShadow:'0 0 80px rgba(24,119,242,.95)',duration:.35,ease:'power2.out'}},{51.08-48.3:.2f});\n"
            f"    tl.fromTo('#{sid}-c1',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:'expo.out'}},{50.32-48.3:.2f});\n")
        for i in range(5):
            t0 = 0.9 + i * 0.45
            s += f"    tl.fromTo('#{sid}-d{i}',{{x:0,opacity:0}},{{x:200,opacity:1,duration:.55,ease:'power1.inOut'}},{t0:.2f});\n"
            s += f"    tl.to('#{sid}-d{i}',{{opacity:0,duration:.12}},{t0+.62:.2f});\n"
        return s + leave(sid, d)
    add(sid, 48.3, 52.02, body, css, js)

# ---------------------------------------------------------------- M7 : it processes
def m_process():
    sid = "mproc"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid)}
      <div id="{sid}-frame" class="frame">{vid(sid+'-v', 'assets/media/integrations.mp4', 3.42, 0.0)}</div>
      <div id="{sid}-c1" class="chip" style="left:230px;top:1110px"><span class="ic"><img src="{ICON['claude']}" alt=""/></span>Claude s'en occupe</div>
    </div>"""
    def js(d):
        return (enter(sid, "blur") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-c1',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:'expo.out'}},{60.5-59.5:.2f});\n"
            + leave(sid, d, "whip"))
    add(sid, 59.5, 62.92, body, "", js)

# ---------------------------------------------------------------- M8 : campaign launched
def m_campaign():
    sid = "mcamp"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid, (600, 520, 600))}
      <div id="{sid}-frame" class="frame"><img id="{sid}-img" src="assets/media/img-I14.jpg" alt="Campaign readout"/></div>
      <div id="{sid}-c1" class="chip" style="left:150px;top:1062px"><span class="ic"><img src="{ICON['meta']}" alt=""/></span>Campagne lancée <span class="live"></span></div>
      <div id="{sid}-c2" class="chip" style="left:290px;top:1156px">Moi : 0 clic</div>
    </div>"""
    css = """    #root .live { width:18px; height:18px; border-radius:50%; background:#3ddc84; box-shadow:0 0 14px #3ddc84; }"""
    def js(d):
        return (enter(sid, "whip") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-img',{{scale:1.12,x:40}},{{scale:1.0,x:0,duration:{d},ease:'power1.out'}},0);\n"
            f"    tl.fromTo('#{sid}-c1',{{opacity:0,scale:.7}},{{opacity:1,scale:1,duration:.42,ease:'back.out(1.5)'}},{64.06-62.92:.2f});\n"
            f"    tl.fromTo('#{sid}-c2',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:'expo.out'}},{65.28-62.92:.2f});\n"
            + leave(sid, d))
    add(sid, 62.92, 66.6, body, css, js)

# ---------------------------------------------------------------- M9 : sees what you can't
def m_see():
    sid = "msee"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid)}
      <div id="{sid}-frame" class="frame"><img id="{sid}-img" src="assets/media/img-I1.jpg" alt="Dashboard"/></div>
      <div id="{sid}-lens"><img id="{sid}-lensimg" src="assets/media/img-I1.jpg" alt=""/></div>
      <div id="{sid}-c1" class="chip" style="left:210px;top:1150px">Même pour les <b>&nbsp;pros</b></div>
    </div>"""
    # frame 768x432 at (120,610); lens 300 diameter showing the image at 2.2x
    css = f"""    #{sid}-lens {{ position:absolute; left:0; top:0; width:300px; height:300px; border-radius:50%; overflow:hidden;
      border:4px solid rgba(255,255,255,.9); box-shadow:0 0 0 10px rgba(255,255,255,.12), 0 20px 60px rgba(0,0,40,.6), 0 0 50px rgba(140,165,255,.8); }}
    #{sid}-lensimg {{ position:absolute; left:0; top:0; width:1690px; height:950px; max-width:none; object-fit:cover; }}"""
    # lens path: (cx, cy) in frame coords; inner img offset so the same point sits under the lens centre at 2.2x
    pts = [(0.0, 95, 80), (1.3, 560, 120), (2.5, 200, 300), (3.6, 640, 330)]
    def js(d):
        s = enter(sid, "blur") + streak_js(sid, d)
        s += f"    tl.fromTo('#{sid}-lens',{{opacity:0,scale:.5}},{{opacity:1,scale:1,duration:.45,ease:'back.out(1.4)'}},{71.42-69.2:.2f});\n"
        base = 71.42 - 69.2
        for i, (t, cx, cy) in enumerate(pts):
            lx, ly = 120 + cx - 150, 610 + cy - 150
            ix, iy = 150 - cx * 2.2, 150 - cy * 2.2
            if i == 0:
                s += f"    tl.set('#{sid}-lens',{{x:{lx},y:{ly}}},0);\n    tl.set('#{sid}-lensimg',{{x:{ix:.0f},y:{iy:.0f}}},0);\n"
            else:
                pt = base + pts[i-1][0] + 0.2
                du = t - pts[i-1][0] - 0.2
                s += f"    tl.to('#{sid}-lens',{{x:{lx},y:{ly},duration:{du:.2f},ease:'power2.inOut'}},{pt:.2f});\n"
                s += f"    tl.to('#{sid}-lensimg',{{x:{ix:.0f},y:{iy:.0f},duration:{du:.2f},ease:'power2.inOut'}},{pt:.2f});\n"
        s += f"    tl.fromTo('#{sid}-c1',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.45,ease:'expo.out'}},{72.9-69.2:.2f});\n"
        return s + leave(sid, d)
    add(sid, 69.2, 74.62, body, css, js)

# ---------------------------------------------------------------- End card
def m_end():
    sid = "mend"
    body = f"""    <div id="{sid}-stage" class="stage">{world(sid, (190, 760, 700))}
      <img id="{sid}-star" src="{ICON['claude']}" alt="Claude"/>
      <img id="{sid}-word" src="assets/brand/claude-text-white.svg" alt="Claude"/>
      <div id="{sid}-tag">Tes campagnes, <span class="pill">pilotées par l'IA.</span></div>
      <div id="{sid}-btn"><img src="{ICON['tiktok']}" alt=""/><span id="{sid}-btxt">Abonne-toi</span><span id="{sid}-btxt2">Abonné ✓</span></div>
    </div>"""
    css = f"""    #{sid}-star {{ position:absolute; left:445px; top:420px; width:190px; height:190px; }}
    #{sid}-word {{ position:absolute; left:300px; top:640px; width:480px; height:119px; }}
    #{sid}-tag {{ position:absolute; left:120px; width:840px; top:820px; text-align:center; font-size:50px; font-weight:600; letter-spacing:-.5px; }}
    #root .pill {{ display:inline-block; padding:2px 22px 6px; border-radius:999px; border:3px solid rgba(210,222,255,.95); background:rgba(90,120,255,.28);
      box-shadow:0 0 26px rgba(130,160,255,.75), inset 0 0 14px rgba(170,190,255,.5); }}
    #{sid}-btn {{ position:absolute; left:255px; top:1010px; width:570px; height:118px; border-radius:999px; background:#fe2c55; color:#fff;
      display:flex; align-items:center; justify-content:center; gap:20px; font-size:46px; font-weight:800; box-shadow:0 22px 50px rgba(254,44,85,.45); overflow:hidden; }}
    #{sid}-btn img {{ width:50px; height:50px; filter: invert(1); }}
    #{sid}-btxt2 {{ position:absolute; left:0; right:0; text-align:center; opacity:0; }}"""
    def js(d):
        return (enter(sid, "iris") + streak_js(sid, d) +
            f"    tl.fromTo('#{sid}-star',{{scale:.2,rotation:-140,opacity:0}},{{scale:1,rotation:0,opacity:1,duration:.75,ease:'expo.out'}},.1);\n"
            f"    tl.fromTo('#{sid}-word',{{clipPath:'inset(0 100% 0 0)'}},{{clipPath:'inset(0 0% 0 0)',duration:.55,ease:'power3.out'}},.35);\n"
            f"    tl.fromTo('#{sid}-tag',{{opacity:0,filter:'blur(8px)'}},{{opacity:1,filter:'blur(0px)',duration:.25,ease:'power2.out'}},.7);\n"
            f"    tl.fromTo('#{sid}-btn',{{opacity:0,y:60,scale:.9}},{{opacity:1,y:0,scale:1,duration:.55,ease:'back.out(1.5)'}},1.0);\n"
            f"    tl.to('#{sid}-btn',{{scale:.93,duration:.09,ease:'power2.in'}},2.05);\n"
            f"    tl.to('#{sid}-btn',{{scale:1,backgroundColor:'#2b2b33',duration:.3,ease:'back.out(2)'}},2.14);\n"
            f"    tl.to('#{sid}-btxt',{{opacity:0,duration:.1}},2.14);\n"
            f"    tl.to('#{sid}-btn img',{{opacity:0,duration:.1}},2.14);\n"
            f"    tl.to('#{sid}-btxt2',{{opacity:1,duration:.15}},2.18);\n")
    add(sid, END_START, DUR, body, css, js)

# ---------------------------------------------------------------- A-roll overlays (chips over the talking head)
def ov(sid, start, end, chip_html, top, left=150):
    body = f"""    <div id="{sid}-stage" class="stage">
      <div id="{sid}-c" class="chip dark" style="left:{left}px;top:{top}px">{chip_html}</div>
    </div>"""
    css = """    #root .dark { background: linear-gradient(160deg, rgba(20,30,110,.82), rgba(10,16,70,.82)); border-color: rgba(190,205,255,.55); }"""
    def js(d):
        return (f"    tl.fromTo('#{sid}-c',{{opacity:0,y:30,scale:.9,filter:'blur(6px)'}},{{opacity:1,y:0,scale:1,filter:'blur(0px)',duration:.45,ease:'back.out(1.4)'}},0);\n"
                f"    tl.to('#{sid}-c',{{opacity:0,y:-10,filter:'blur(6px)',duration:.22,ease:'power3.in'}},{d-.24:.2f});\n")
    add(sid, start, end, body, css, js, lane=2)

m_claude(); m_pc(); m_app(); m_session(); m_prompt(); m_fb(); m_process(); m_campaign(); m_see(); m_end()
ov("ovapp", 15.5, 17.0, f'<span class="ic" style="background:none"><img src="assets/claude/app-icon.png" alt="" style="width:52px;height:52px;border-radius:12px"/></span>Application Claude', 560, 220)
ov("ovtv1", 18.1, 21.65, f'<span class="ic"><img src="{ICON["meta"]}" alt=""/></span>Claude lance la campagne', 520, 160)
ov("ovok", 57.6, 59.45, f'<span class="ic"><img src="assets/brand/Facebook_Logo_2023.png" alt=""/></span>Compte connecté <span class="ok">✓</span>', 560, 200)
ov("ovtv2", 75.9, 78.75, f'<span class="ic"><img src="{ICON["claude"]}" alt=""/></span>Il analyse chaque détail', 520, 170)

# ---------------------------------------------------------------- A-roll (talking head) with camera moves
# TV on the back wall: centre (415, 725) in the 1080x1920 plate.
def tv_zoom(s=2.2, target=(540, 860)):
    cx, cy = 540, 960
    px, py = 415, 725
    return dict(scale=s, x=round(target[0] - cx - s * (px - cx)), y=round(target[1] - cy - s * (py - cy)))

CAM = [  # (time, duration, ease, state)
    (0.0, 0.0, None, dict(scale=1.06, x=0, y=0)),
    (2.12, 0.28, "power3.out", dict(scale=1.16, x=0, y=60)),
    (3.86, 0.0, None, dict(scale=1.0, x=0, y=0)),       # "campagnes publicitaires" punch
    (5.86, 0.0, None, dict(scale=1.0, x=0, y=0)),                   # back from logo screen, wide
    (6.6, 1.3, "power2.inOut", dict(scale=1.12, x=0, y=40)),        # push on "je t'explique tout"
    (8.2, 0.0, None, dict(scale=1.04, x=0, y=0)),                   # cut (his own cut at 8.2)
    (14.36, 0.0, None, dict(scale=1.1, x=0, y=30)),                 # back from PC screen
    (16.9, 0.75, "power2.inOut", tv_zoom(1.7, (540, 720))),                        # "comme vous pouvez voir là" -> TV
    (21.72, 0.5, "power3.inOut", dict(scale=1.04, x=0, y=0)),       # "Voilà"
    (23.18, 0.25, "power3.out", dict(scale=1.15, x=0, y=70)),
    (30.16, 0.0, None, dict(scale=1.04, x=0, y=0)),
    (31.36, 0.28, "power3.out", dict(scale=1.14, x=0, y=60)),       # "te connectes"
    (35.76, 0.0, None, dict(scale=1.06, x=0, y=20)),
    (37.66, 0.26, "power3.out", dict(scale=1.16, x=0, y=70)),       # "dire à Claude"
    (45.62, 0.0, None, dict(scale=1.04, x=0, y=0)),
    (46.38, 0.28, "power3.out", dict(scale=1.15, x=0, y=60)),       # "Maintenant"
    (52.02, 0.0, None, dict(scale=1.03, x=0, y=0)),
    (54.0, 1.6, "power2.inOut", dict(scale=1.12, x=0, y=40)),
    (57.46, 0.24, "power3.out", dict(scale=1.2, x=0, y=90)),        # "c'est bon"
    (66.6, 0.0, None, dict(scale=1.04, x=0, y=0)),
    (66.82, 0.22, "power3.out", dict(scale=1.18, x=0, y=80)),       # "je ne fais rien"
    (67.24, 0.4, "power2.inOut", dict(scale=1.06, x=0, y=20)),
    (74.62, 0.0, None, dict(scale=1.04, x=0, y=0)),
    (75.3, 0.8, "power2.inOut", tv_zoom(2.0, (540, 880))),          # "Vous voyez ... chaque détail"
    (78.7, 0.55, "power3.inOut", dict(scale=1.04, x=0, y=0)),       # "Donc"
    (80.9, 0.26, "power3.out", dict(scale=1.17, x=0, y=70)),        # "travailler avec Claude"
]

def aroll():
    sid = "aroll"
    js = ""
    for t, d, ease, st in CAM:
        props = ",".join(f"{k}:{v}" for k, v in st.items())
        if d == 0:
            js += f"    tl.set('#ar-cam',{{{props}}},{t});\n"
        else:
            js += f"    tl.to('#ar-cam',{{{props},duration:{d},ease:'{ease}'}},{t});\n"
    body = f"""    <div id="ar-cam"><video id="ar-vid" class="clip" data-start="0" data-duration="{AROLL_DUR}" data-track-index="0" muted playsinline src="assets/media/aroll.mp4"></video></div>
    <div id="ar-scrim"></div>"""
    css = """    #ar-cam { position:absolute; inset:0; transform-origin:540px 960px; }
    #ar-vid { position:absolute; inset:0; width:1080px; height:1920px; object-fit:cover; }
    #ar-scrim { position:absolute; left:0; top:0; width:1080px; height:760px;
      background: linear-gradient(180deg, rgba(6,10,45,.62) 0%, rgba(6,10,45,.40) 45%, rgba(6,10,45,0) 100%); }"""
    return scene(sid, body, css, js)

# ---------------------------------------------------------------- Captions
KEYWORDS = ["campagnes", "campagne", "claude", "pc", "téléphone", "application", "navigateur", "compte", "session", "important",
            "veux", "lancement", "analyse", "facebook", "connecter", "connectes", "fenêtre", "bon", "traiter", "rien", "voir",
            "professionnel", "détail", "tout.", "travailler", "minutes", "meilleure", "clairement", "demandes", "recommande", "seul"]

def load_words():
    raw = json.load(open(f"{OUT}/src/words.json"))
    words = []
    for w in raw:
        t = w["text"].replace("cloud", "Claude").replace("Cloud", "Claude")
        if t.startswith("'") and words:
            words[-1]["text"] += t
            words[-1]["end"] = w["end"]
            continue
        words.append(dict(text=t, start=w["start"], end=w["end"]))
    # last token "Claude." at 81.72 is a 0.2 s echo of the previous word
    if words[-1]["text"].lower().startswith("claude") and words[-2]["text"].lower().startswith("claude"):
        words.pop()
    words[0]["start"] = 0.12
    return words

def groups(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        chars = sum(len(x["text"]) + 1 for x in cur)
        stop = w["text"][-1] in ".?!"
        comma = w["text"][-1] == "," and (len(cur) >= 2 and chars >= 10)
        gap = (nxt["start"] - w["end"]) if nxt else 9
        nlen = len(nxt["text"]) + 1 if nxt else 0
        full = len(cur) >= 4 or chars + nlen > 26
        if not nxt or full or stop or comma or (gap >= 0.35 and len(cur) >= 2):
            out.append(cur); cur = []
    return out

def norm(t):
    return re.sub(r"[^\wàâçéèêëîïôûùüÿœ.]", "", t.lower())

def captions():
    sid = "captions"
    ws = load_words()
    gs = groups(ws)
    body, js = "", ""
    for gi, g in enumerate(gs):
        g0 = max(0.1, g[0]["start"] - 0.04)
        nxt = gs[gi + 1][0]["start"] - 0.04 if gi + 1 < len(gs) else END_START - 0.05
        g1 = min(nxt, g[-1]["end"] + 0.7)
        g1 = min(g1, END_START - 0.05)
        kw = None
        for wi, w in enumerate(g):
            if norm(w["text"]).strip(".,") in KEYWORDS or norm(w["text"]) in KEYWORDS:
                kw = wi
        spans = []
        for wi, w in enumerate(g):
            txt = html.escape(w["text"])
            cls = "w pill" if wi == kw else "w"
            spans.append(f'<span id="cw{gi}_{wi}" class="{cls}">{txt}</span>')
        body += f'    <div id="cg{gi}" class="cg clip" data-start="{g0:.3f}" data-duration="{g1-g0:.3f}" data-track-index="0"><div class="cl">{" ".join(spans)}</div></div>\n'
        for wi, w in enumerate(g):
            t = max(0, w["start"] - g0 - 0.03)
            if wi == kw:
                js += f"    tl.fromTo('#cw{gi}_{wi}',{{opacity:0,scale:.82,filter:'blur(6px)'}},{{opacity:1,scale:1,filter:'blur(0px)',duration:.22,ease:'back.out(1.6)'}},{g0+t:.3f});\n"
            else:
                js += f"    tl.fromTo('#cw{gi}_{wi}',{{opacity:0,filter:'blur(6px)'}},{{opacity:1,filter:'blur(0px)',duration:.13,ease:'power2.out'}},{g0+t:.3f});\n"
        js += f"    tl.to('#cg{gi} .cl',{{opacity:0,filter:'blur(6px)',duration:.12,ease:'power2.in'}},{g1-0.13:.3f});\n"
    css = """    #root { position:absolute; inset:0; font-family:Inter, sans-serif; }
    #root .cg { position:absolute; left:120px; width:768px; top:330px; height:260px; display:flex; align-items:flex-start; justify-content:center; overflow:visible; }
    #root .cl { text-align:center; font-size:66px; line-height:1.28; font-weight:700; letter-spacing:-1.2px; color:#fff;
      text-shadow: 0 4px 22px rgba(0,0,40,.55), 0 1px 2px rgba(0,0,40,.6); }
    #root .w { display:inline-block; }
    #root .pill { padding:0 22px 4px; margin:0 4px; border-radius:999px; border:3px solid rgba(215,226,255,.95);
      background: rgba(80,110,255,.30); color:#eef2ff;
      box-shadow: 0 0 26px rgba(130,160,255,.8), inset 0 0 14px rgba(170,190,255,.55); }"""
    return scene(sid, body, css, js), gs

# ---------------------------------------------------------------- Sound design (Mixkit, royalty free)
SFX = [  # (id, file, start, volume)
    ("s01", "whoosh-fast", 4.10, 0.55), ("s02", "pop-long", 4.40, 0.5),
    ("s03", "air-woosh", 5.70, 0.35),
    ("s04", "sweep-small", 9.86, 0.6), ("s05", "pop-click", 10.10, 0.45), ("s06", "select-click", 13.86, 0.5),
    ("s07", "pop-whoosh-light", 15.50, 0.6),
    ("s08", "air-zoom", 16.80, 0.45), ("s09", "msg-pop", 18.12, 0.45), ("s10", "sweep-small", 21.66, 0.45),
    ("s11", "whoosh-fast", 24.80, 0.5), ("s12", "pop-long", 25.70, 0.45), ("s13", "select-click", 27.98, 0.5), ("s14", "confirm", 29.30, 0.35),
    ("s15", "air-woosh", 33.15, 0.45), ("s16", "ui-click", 34.10, 0.6), ("s17", "pop-click", 34.86, 0.45),
    ("s18", "sweep-small", 37.92, 0.55), ("s19", "typing-laptop", 38.30, 0.22), ("s20", "pop-whoosh-light", 41.74, 0.6), ("s21", "pop-whoosh-light", 43.08, 0.6),
    ("s22", "whoosh-fast", 48.20, 0.5), ("s23", "ui-start", 49.10, 0.35), ("s24", "pop-click", 51.10, 0.45),
    ("s25", "confirm", 57.62, 0.4),
    ("s26", "air-woosh", 59.36, 0.45), ("s27", "sweep-small", 62.84, 0.55), ("s28", "notif-positive", 64.06, 0.35),
    ("s29", "whoosh-fast", 69.10, 0.5), ("s30", "air-zoom", 71.40, 0.4), ("s31", "pop-click", 73.74, 0.4),
    ("s32", "air-zoom", 75.20, 0.4), ("s33", "msg-pop", 76.22, 0.4),
    ("s34", "intro-transition", 81.60, 0.45), ("s35", "select-click", 83.78, 0.6),
]

def build():
    cap_html, gs = captions()
    open(f"{OUT}/compositions/captions.html", "w").write(cap_html)
    open(f"{OUT}/compositions/aroll.html", "w").write(aroll())
    hosts = f'      <div id="aroll" data-composition-id="aroll" data-composition-src="compositions/aroll.html" data-start="0" data-duration="{AROLL_DUR}" data-track-index="0" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:1"></div>\n'
    for sid, (st, du, htm, lane) in scenes.items():
        open(f"{OUT}/compositions/{sid}.html", "w").write(htm)
        z = 2 if lane == 1 else 3
        hosts += f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{st}" data-duration="{du}" data-track-index="{lane}" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:{z}"></div>\n'
    hosts += f'      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{END_START}" data-track-index="4" data-track-kind="captions" data-width="{W}" data-height="{H}" style="z-index:6"></div>\n'
    audio = f'      <audio id="voice" src="assets/media/voix.m4a" data-start="0" data-duration="{AROLL_DUR}" data-track-index="5" data-volume="1"></audio>\n'
    audio += f'      <audio id="music" src="assets/music/digital-clouds.mp3" data-start="0" data-duration="{DUR}" data-media-start="0" data-track-index="6" data-volume="0.13" data-fade-in="0.6" data-fade-out="2.2"></audio>\n'
    lanes = []
    for sid, f, st, vol in SFX:
        dur = {"typing-laptop": 3.2, "intro-transition": 3.0, "impact": 3.0}.get(f, None)
        # one lane unless overlapping
        lane = 7
        while any(l == lane and st < e for l, e in lanes):
            lane += 1
        import subprocess
        fd = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{OUT}/assets/sfx/{f}.mp3"], capture_output=True, text=True).stdout)
        d = dur or round(fd, 2)
        lanes.append((lane, st + d))
        fade = ' data-fade-out="0.6"' if dur else ""
        audio += f'      <audio id="{sid}" src="assets/sfx/{f}.mp3" data-start="{st}" data-duration="{d}" data-track-index="{lane}" data-volume="{vol}"{fade}></audio>\n'
    index = f"""<!doctype html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:#070c36; }}
      #bg {{ position:absolute; inset:0; background:#070c36; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
      <div id="bg" class="clip" data-start="0" data-duration="{DUR}" data-track-index="0"></div>
{hosts}{audio}    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    open(f"{OUT}/index.html", "w").write(index)
    print("groups:", len(gs))
    for g in gs:
        print(f"  {g[0]['start']:6.2f}  " + " ".join(w["text"] for w in g))

build()
