import sys
D=sys.argv[1]; W,H=1080,1920
BASE="""#root{position:absolute;inset:0;background:#f7f4ec;color:#0b0b0b;font-family:Inter,sans-serif;overflow:hidden}
    #root .serif{font-family:'Playfair Display',serif}
    #root .gold{color:#9a720c}
    #root .abs{position:absolute}"""
def scene(id,body,css,js):
    return f"""<template>
  <style>
    {BASE}
    {css}
  </style>
  <div id="root" data-composition-id="{id}" data-width="{W}" data-height="{H}">
{body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{js}
    window.__timelines["{id}"] = tl;
  </script>
</template>
"""
P=[('p0.jpg','Photochromique T1','7 500','10 000'),('p10.jpg','Photochromique TS4','9 000','13 000'),
   ('p2.jpg','Photochromique T2','10 000','13 500'),
   ('p5.jpg','Photochromique T8','12 000','16 500'),('p4.jpg','Photochromique TS1','15 000','18 500')]
hook=scene('hook',"""
    <div id="hk-img" class="abs"><img src="assets/p3.jpg" alt="" data-layout-allow-overflow/></div>
    <h1 id="hk-t1" class="abs serif">Clair <em>dedans</em>.</h1>
    <h1 id="hk-t2" class="abs serif"><em class="gold">Teinté</em> au soleil.</h1>
    <div id="hk-pill" class="abs">Dès 7 500 FCFA</div>
""","""
    #hk-img{top:640px;left:170px;width:560px;height:440px;border-radius:40px;overflow:hidden;box-shadow:0 24px 50px rgba(0,0,0,.16)}
    #hk-img img{width:100%;height:100%;object-fit:cover;display:block}
    #hk-t1{top:330px;left:120px;width:660px;text-align:center;font-size:96px;font-weight:400;line-height:1}
    #hk-t2{top:450px;left:120px;width:660px;text-align:center;font-size:96px;font-weight:400;line-height:1}
    #hk-pill{top:1110px;left:250px;width:400px;text-align:center;background:#0b0b0b;color:#fff;font-weight:900;font-size:40px;padding:22px 0;border-radius:999px}
""","""
    tl.fromTo('#hk-t1',{opacity:1,y:20},{opacity:1,y:0,duration:.5,ease:'power4.out'},0);
    tl.fromTo('#hk-t2',{opacity:0,y:40},{opacity:1,y:0,duration:.5,ease:'power4.out'},.5);
    tl.fromTo('#hk-img',{opacity:1,scale:.92},{opacity:1,scale:1,duration:.6,ease:'power3.out'},0);
    tl.fromTo('#hk-img img',{scale:1.15},{scale:1,duration:2.6,ease:'none'},0);
    tl.fromTo('#hk-pill',{opacity:0,scale:.6},{opacity:1,scale:1,duration:.4,ease:'back.out(2.2)'},1.0);
""")
SEG=1.8
body='    <div id="gm-head" class="abs serif"><em>La gamme</em> photochromique</div>\n'
css="""#gm-head{top:320px;left:120px;width:660px;text-align:center;font-size:52px;line-height:1}
    .gm-c{position:absolute;inset:0}
    .gm-card{position:absolute;top:410px;left:150px;width:600px;height:600px;border-radius:44px;overflow:hidden;background:#fff;box-shadow:0 26px 56px rgba(0,0,0,.16)}
    .gm-card img{width:100%;height:100%;object-fit:cover;display:block}
    .gm-n{position:absolute;top:1040px;left:120px;width:660px;text-align:center;font-size:40px;font-weight:800}
    .gm-p{position:absolute;top:1100px;left:120px;width:660px;text-align:center;font-size:64px;font-weight:900;line-height:1}
    .gm-p s{font-size:34px;color:#6f6a5f;font-weight:700;margin-left:10px}
    .gm-k{position:absolute;top:1190px;left:120px;width:660px;text-align:center;font-size:30px;font-weight:800;letter-spacing:4px;color:#6f6a5f}"""
js="    tl.fromTo('#gm-head',{opacity:0,y:-20},{opacity:1,y:0,duration:.4,ease:'power3.out'},0);\n"
for i,(img,n,pr,old) in enumerate(P):
    t=round(i*SEG,2)
    body+=f"""    <div id="gm-c{i}" class="gm-c clip" data-start="{t}" data-duration="{SEG}" data-track-index="1">
      <div id="gm-card{i}" class="gm-card"><img id="gm-img{i}" src="assets/{img}" alt="{n}" data-layout-allow-overflow/></div>
      <div id="gm-n{i}" class="gm-n">{n}</div>
      <div id="gm-p{i}" class="gm-p"><span class="gold">{pr} FCFA</span> <s>{old}</s></div>
      <div id="gm-k{i}" class="gm-k">{i+1} / {len(P)}</div>
    </div>
"""
    js+=f"""    tl.fromTo('#gm-card{i}',{{opacity:0,x:140,rotation:5}},{{opacity:1,x:0,rotation:0,duration:.35,ease:'power4.out'}},{t});
    tl.fromTo('#gm-img{i}',{{scale:1.15}},{{scale:1.02,duration:{SEG},ease:'none'}},{t});
    tl.fromTo('#gm-n{i}',{{opacity:0,y:24}},{{opacity:1,y:0,duration:.3,ease:'power3.out'}},{t+.12});
    tl.fromTo('#gm-p{i}',{{opacity:0,scale:.85}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2)'}},{t+.2});
    tl.fromTo('#gm-k{i}',{{opacity:0}},{{opacity:1,duration:.2}},{t+.2});
"""
gamme=scene('gamme',body,css,js)
TICK=('LIVRAISON RAPIDE &nbsp;<span style="color:#d9a520">◆</span>&nbsp; PAIEMENT À LA LIVRAISON &nbsp;<span style="color:#d9a520">◆</span>&nbsp; DOUALA · YAOUNDÉ &nbsp;<span style="color:#d9a520">◆</span>&nbsp; ')*4
open(f'{D}/compositions/hook.html','w').write(hook)
open(f'{D}/compositions/gamme.html','w').write(gamme)
order=[('hook',2.6),('gamme',SEG*len(P)),('cta',3.4)]
t=0;hosts=''
for k,d in order:
    hosts+=f'      <div id="{k}" data-composition-id="{k}" data-composition-src="compositions/{k}.html" data-start="{round(t,2)}" data-duration="{round(d,2)}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>\n'
    t+=d
T=round(t,2)
open(f'{D}/index.html','w').write(f"""<!doctype html>
<html lang="fr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:#f7f4ec; }}
      #bg {{ position:absolute; inset:0; background:#f7f4ec; }}
      #band {{ position:absolute; left:0; top:1330px; width:{W}px; height:96px; background:#0b0b0b; overflow:hidden; z-index:5; }}
      #band-txt {{ position:absolute; left:0; top:0; height:96px; line-height:96px; white-space:nowrap; color:#fff; font-family:Inter,sans-serif; font-weight:900; font-size:30px; letter-spacing:3px; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{T}" data-width="{W}" data-height="{H}">
      <div id="bg" class="clip" data-start="0" data-duration="{T}" data-track-index="0"></div>
      <div id="band" class="clip" data-start="0" data-duration="{T}" data-track-index="2" data-layout-allow-safe-zone data-layout-allow-overflow><div id="band-txt">{TICK}</div></div>
{hosts}    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo('#band-txt',{{x:0}},{{x:-1600,duration:{T},ease:'none'}},0);
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")
print('total',T)
