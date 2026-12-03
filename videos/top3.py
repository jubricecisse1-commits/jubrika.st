import os,sys,json
D=sys.argv[1]; os.makedirs(D+'/compositions',exist_ok=True)
W,H=1080,1920
CSS_BASE="""
#root{position:absolute;inset:0;background:#f7f4ec;color:#0b0b0b;font-family:Inter,sans-serif;overflow:hidden}
.serif{font-family:'Playfair Display',serif}
.gold{color:#c99718}
.abs{position:absolute}
"""
P=[
 dict(img='p3.jpg',n='01',name='Photochromique Premium PX1',tag='Clair dedans, teinté au soleil',price='17 000',old='22 000',off='-23%'),
 dict(img='p6.jpg',n='02',name='Photochromique Blue Effect B1',tag='Écrans le jour, soleil dehors',price='15 000',old='19 000',off='-21%'),
 dict(img='p12.jpg',n='03',name='Polarisée réglable RGB1',tag='Teinte réglable, zéro reflet',price='16 500',old='20 000',off='-18%'),
]
def scene(id,body,css,js,dur):
    return f"""<template>
  <style>{CSS_BASE.replace('#root','#'+id+'-root') if False else ''}
    #root{{position:absolute;inset:0;background:#f7f4ec;color:#0b0b0b;font-family:Inter,sans-serif;overflow:hidden}}
    #root .serif{{font-family:'Playfair Display',serif}}
    #root .gold{{color:#9a720c}}
    #root .abs{{position:absolute}}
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
files={}
# hook
files['hook']=scene('hook',f"""
    <div id="hook-kicker" class="abs">À SAUVEGARDER</div>
    <h1 id="hook-t1" class="abs serif">Les <em class="gold">3 seules</em></h1>
    <h1 id="hook-t2" class="abs serif"><em>lunettes</em> qu'il te faut</h1>
    <div id="hook-line" class="abs"></div>
    <div id="hook-row" class="abs">
      {''.join(f'<div class="hook-th" id="hook-th{i}"><img src="assets/{p["img"]}" alt=""/></div>' for i,p in enumerate(P))}
    </div>
""","""
    #hook-kicker{top:400px;left:120px;width:660px;text-align:center;font-size:30px;font-weight:700;letter-spacing:8px;color:#6f6a5f}
    #hook-t1{top:470px;left:120px;width:660px;text-align:center;font-size:104px;line-height:1;font-weight:400;font-style:italic;margin:0}
    #hook-t2{top:595px;left:120px;width:660px;text-align:center;font-size:64px;line-height:1.05;font-weight:400;margin:0}
    #hook-line{top:730px;left:120px;width:660px;height:3px;background:#0b0b0b;transform-origin:left center}
    #hook-row{top:790px;left:120px;width:660px;display:flex;justify-content:space-between}
    .hook-th{width:204px;height:204px;border-radius:40px;overflow:hidden;background:#fff;box-shadow:0 18px 40px rgba(0,0,0,.14)}
    .hook-th img{width:100%;height:100%;object-fit:cover;display:block}
""","""
    tl.fromTo('#hook-kicker',{opacity:1,y:-10},{opacity:1,y:0,duration:.35,ease:'power3.out'},0);
    tl.fromTo('#hook-t1',{opacity:1,y:20},{opacity:1,y:0,duration:.5,ease:'power4.out'},0);
    tl.fromTo('#hook-t2',{opacity:1,y:20},{opacity:1,y:0,duration:.5,ease:'power4.out'},.15);
    tl.fromTo('#hook-line',{scaleX:.3},{scaleX:1,duration:.6,ease:'power2.inOut'},.3);
    tl.fromTo('.hook-th',{opacity:1,y:40,scale:.9},{opacity:1,y:0,scale:1,duration:.45,ease:'back.out(1.6)',stagger:.1},0);
    tl.to('.hook-th',{y:-10,duration:.9,ease:'sine.inOut',stagger:.1,yoyo:true,repeat:1},1.2);
""",2.4)
for i,p in enumerate(P):
    sid=f'prod{i+1}'
    files[sid]=scene(sid,f"""
    <div id="{sid}-card" class="abs"><img id="{sid}-img" src="assets/{p['img']}" alt="{p['name']}" data-layout-allow-overflow/></div>
    <div id="{sid}-num" class="abs serif">N°{p['n']}</div>
    <div id="{sid}-badge" class="abs">{p['off']}</div>
    <div id="{sid}-tag" class="abs serif">{p['tag']}</div>
    <div id="{sid}-name" class="abs">{p['name']}</div>
    <div id="{sid}-price" class="abs"><span class="gold">{p['price']} FCFA</span> <s>{p['old']}</s></div>
""",f"""
    #{sid}-num{{top:345px;left:145px;z-index:3;font-size:44px;font-style:italic;line-height:1;background:#f7f4ec;padding:10px 20px;border-radius:999px}}
    #{sid}-card{{top:320px;left:120px;width:660px;height:660px;border-radius:48px;overflow:hidden;background:#fff;box-shadow:0 30px 60px rgba(0,0,0,.18)}}
    #{sid}-img{{width:100%;height:100%;object-fit:cover;display:block}}
    #{sid}-badge{{top:345px;left:610px;z-index:3;background:#0b0b0b;color:#fff;font-weight:900;font-size:36px;padding:14px 22px;border-radius:999px}}
    #{sid}-tag{{top:1010px;left:120px;width:660px;text-align:center;font-style:italic;font-size:46px;line-height:1.1}}
    #{sid}-name{{top:1080px;left:120px;width:660px;text-align:center;font-weight:700;font-size:34px;color:#3a372f}}
    #{sid}-price{{top:1135px;left:120px;width:660px;text-align:center;font-weight:900;font-size:56px;line-height:1}}
    #{sid}-price s{{font-size:34px;color:#6f6a5f;font-weight:700;margin-left:10px}}
""",f"""
    tl.fromTo('#{sid}-card',{{opacity:0,scale:.82,rotation:-4}},{{opacity:1,scale:1,rotation:0,duration:.5,ease:'power4.out'}},0);
    tl.fromTo('#{sid}-img',{{scale:1.18}},{{scale:1.02,duration:2.4,ease:'none'}},0);
    tl.fromTo('#{sid}-num',{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.4,ease:'power3.out'}},.15);
    tl.fromTo('#{sid}-badge',{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.35,ease:'back.out(2.2)'}},.55);
    tl.fromTo('#{sid}-tag',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.4,ease:'power3.out'}},.3);
    tl.fromTo('#{sid}-name',{{opacity:0,y:30}},{{opacity:1,y:0,duration:.4,ease:'power3.out'}},.42);
    tl.fromTo('#{sid}-price',{{opacity:0,y:30,scale:.9}},{{opacity:1,y:0,scale:1,duration:.45,ease:'back.out(1.8)'}},.6);
""",2.4)
tiles=''.join(f"""<div class="rc-tile" id="rc-tile{i}"><div class="rc-ic"><img src="assets/{p['img']}" alt=""/></div><div class="rc-n">{p['name'].split()[-1]}</div><div class="rc-t">{p['price']} F</div></div>""" for i,p in enumerate(P))
files['recap']=scene('recap',f"""
    <div id="rc-panel" class="abs">
      <div id="rc-title" class="serif">Les <em class="gold">seules</em> 3</div>
      <div id="rc-shot">CAPTURE ÇA</div>
      <div id="rc-line"></div>
      <div id="rc-row">{tiles}</div>
    </div>
""","""
    #rc-panel{top:400px;left:120px;width:660px;height:640px;background:#fffdf8;border-radius:44px;box-shadow:0 30px 70px rgba(0,0,0,.12);padding:50px 32px}
    #rc-title{font-size:84px;font-style:italic;line-height:1}
    #rc-shot{position:absolute;top:150px;right:32px;font-size:28px;font-weight:700;letter-spacing:3px;color:#6f6a5f}
    #rc-line{margin:90px 0 50px;height:2px;background:#e4e2da;transform-origin:left center}
    #rc-row{display:flex;justify-content:space-between}
    .rc-tile{width:190px;text-align:center}
    .rc-ic{width:178px;height:178px;margin:0 auto 26px;border-radius:44px;overflow:hidden;background:#fff;box-shadow:0 10px 26px rgba(0,0,0,.12)}
    .rc-ic img{width:100%;height:100%;object-fit:cover;display:block}
    .rc-n{font-size:42px;font-weight:900;letter-spacing:-1px}
    .rc-t{font-size:32px;color:#9a720c;font-weight:800;margin-top:8px}
""","""
    tl.fromTo('#rc-panel',{opacity:0,y:90},{opacity:1,y:0,duration:.5,ease:'power4.out'},0);
    tl.fromTo('#rc-line',{scaleX:0},{scaleX:1,duration:.5,ease:'power2.inOut'},.25);
    tl.fromTo('#rc-shot',{opacity:0},{opacity:1,duration:.3},.4);
    tl.fromTo('.rc-tile',{opacity:0,y:50},{opacity:1,y:0,duration:.4,ease:'back.out(1.7)',stagger:.12},.35);
""",2.4)
files['cta']=scene('cta',"""
    <img id="cta-logo" class="abs" src="assets/logo.png" alt="Jubrika"/>
    <div id="cta-btn" class="abs">Commande sur WhatsApp</div>
    <div id="cta-l1" class="abs serif"><em>Paiement à la livraison</em></div>
    <div id="cta-l2" class="abs">DOUALA · YAOUNDÉ</div>
""","""
    #cta-logo{top:380px;left:120px;width:660px}
    #cta-btn{top:640px;left:120px;width:660px;text-align:center;background:#0f7a3e;color:#fff;font-weight:900;font-size:42px;padding:34px 0;border-radius:999px;box-shadow:0 20px 40px rgba(15,122,62,.3)}
    #cta-l1{top:860px;left:120px;width:660px;text-align:center;font-size:56px;line-height:1.1}
    #cta-l2{top:1040px;left:120px;width:660px;text-align:center;font-size:34px;font-weight:800;letter-spacing:6px;color:#9a720c}
""","""
    tl.fromTo('#cta-logo',{opacity:0,scale:.85},{opacity:1,scale:1,duration:.5,ease:'power4.out'},0);
    tl.fromTo('#cta-btn',{opacity:0,y:50},{opacity:1,y:0,duration:.45,ease:'back.out(1.7)'},.3);
    tl.to('#cta-btn',{scale:1.05,duration:.35,ease:'sine.inOut',yoyo:true,repeat:3},1.0);
    tl.fromTo('#cta-l1',{opacity:0,y:30},{opacity:1,y:0,duration:.4,ease:'power3.out'},.55);
    tl.fromTo('#cta-l2',{opacity:0,y:30},{opacity:1,y:0,duration:.4,ease:'power3.out'},.7);
""",3.0)
TICK=('LIVRAISON RAPIDE &nbsp;<span style="color:#d9a520">◆</span>&nbsp; PAIEMENT À LA LIVRAISON &nbsp;<span style="color:#d9a520">◆</span>&nbsp; DOUALA · YAOUNDÉ &nbsp;<span style="color:#d9a520">◆</span>&nbsp; ')*4
order=[('hook',2.4),('prod1',2.4),('prod2',2.4),('prod3',2.4),('recap',2.4),('cta',3.0)]
for k,v in files.items(): open(f'{D}/compositions/{k}.html','w').write(v)
t=0;hosts=''
for k,d in order:
    hosts+=f'      <div id="{k}" data-composition-id="{k}" data-composition-src="compositions/{k}.html" data-start="{round(t,2)}" data-duration="{d}" data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>\n'
    t+=d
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
    <div id="root" data-composition-id="main" data-start="0" data-duration="{round(t,2)}" data-width="{W}" data-height="{H}">
      <div id="bg" class="clip" data-start="0" data-duration="{round(t,2)}" data-track-index="0"></div>
      <div id="band" class="clip" data-start="0" data-duration="{round(t,2)}" data-track-index="2" data-layout-allow-safe-zone data-layout-allow-overflow><div id="band-txt">{TICK}</div></div>
{hosts}    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      tl.fromTo('#band-txt',{{x:0}},{{x:-1600,duration:{round(t,2)},ease:'none'}},0);
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""")
print('total',t)
