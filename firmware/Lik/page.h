#pragma once
// Phone control page, served from the ESP32 at http://192.168.4.1  (style: cream / ink / red, chunky keycap UI)
const char PAGE_HTML[] PROGMEM = R"rawliteral(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="theme-color" content="#FEF5E1">
<title>LIK</title>
<style>
:root{--bg:#FEF5E1;--ink:#141414;--red:#ED4027;--blue:#154586;--sand:#F4E9D0;--mute:#6b6457;
--disp:"Archivo","HelveticaNeue-CondensedBlack","Helvetica Neue Condensed Black","Arial Narrow","Roboto Condensed",sans-serif-condensed,Impact,system-ui,sans-serif;
--body:"Inter",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
--mono:"JetBrains Mono",ui-monospace,Menlo,"Roboto Mono",Consolas,monospace;
--key:inset 0 -3px 0 rgba(0,0,0,.18)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;margin:0}
html,body{background:var(--bg);color:var(--ink);overscroll-behavior:none;overflow-x:hidden}
body{font:500 15px/1.4 var(--body);user-select:none;-webkit-user-select:none;padding-bottom:env(safe-area-inset-bottom)}
.disp{font-family:var(--disp);font-weight:900;text-transform:uppercase;letter-spacing:-.01em;line-height:.9;font-stretch:condensed}
.mono{font-family:var(--mono);font-size:11px;letter-spacing:.08em;text-transform:uppercase}
.bar{background:var(--ink);color:var(--bg);text-align:center;padding:7px 10px}
header{display:flex;align-items:center;justify-content:space-between;padding:14px 18px 6px}
.logo{font-size:24px;display:flex;align-items:center;gap:5px}
.logo i{width:9px;height:9px;border-radius:50%;background:var(--red);display:inline-block;margin-top:2px}
.pill{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:7px 11px;box-shadow:inset 0 0 0 1.5px var(--ink)}
.pill b{width:7px;height:7px;border-radius:50%;background:#b9b1a2}
.pill.live b{background:#1f9d55;box-shadow:0 0 0 3px #1f9d5533}
main{max-width:480px;margin:0 auto;padding:0 16px 28px}
.hero{display:flex;align-items:flex-end;justify-content:space-between;gap:10px;margin:14px 2px 12px}
.hero>div{min-width:0}
.hero h1{font-size:clamp(38px,13vw,56px)}
.hero h1 span{color:var(--red)}
.hero p{color:var(--mute);font-size:13px;margin-top:10px;max-width:200px}
#pet{width:clamp(92px,30vw,124px);height:auto;flex:none;margin-bottom:4px}
.seg{display:flex;gap:6px;background:var(--sand);border-radius:999px;padding:5px;margin-bottom:12px}
.seg button{flex:1;border:0;background:none;color:var(--ink);font:600 14px var(--body);padding:12px 8px;border-radius:999px}
.seg button.on{background:var(--ink);color:var(--bg);box-shadow:var(--key)}
.seg button:disabled{opacity:.35}
.card{border-radius:18px;padding:16px;margin:12px 0}
.c-sand{background:var(--sand)}.c-red{background:var(--red);color:var(--bg)}.c-blue{background:var(--blue);color:var(--bg)}
.c-line{box-shadow:inset 0 0 0 1.5px var(--ink)}
.head{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px}
.c-red .mono,.c-blue .mono{color:#fef5e1cc}
.num{color:var(--red)}
.c-red .num{color:var(--ink)}
.stage{background:var(--sand);border-radius:18px;padding:16px 16px 12px}
#joy{position:relative;width:min(80vw,310px);aspect-ratio:1;margin:4px auto 0;border-radius:50%;
 background:var(--bg);box-shadow:inset 0 0 0 2.5px var(--ink),inset 0 0 0 16px var(--bg),inset 0 0 0 17.5px #14141422;touch-action:none}
#joy .ax{position:absolute;background:#14141418}
#joy .v{left:50%;top:14%;bottom:14%;width:1.5px}
#joy .h{top:50%;left:14%;right:14%;height:1.5px}
#joy .lab{position:absolute;font-family:var(--mono);font-size:10px;letter-spacing:.1em;color:var(--mute)}
#knob{position:absolute;width:33%;aspect-ratio:1;left:33.5%;top:33.5%;border-radius:50%;background:var(--red);
 box-shadow:0 0 0 2.5px var(--ink),inset 0 -6px 0 rgba(0,0,0,.2),0 6px 0 -1px #14141433;pointer-events:none;transition:transform .08s}
#knob:after{content:"";position:absolute;left:24%;top:18%;width:22%;height:16%;border-radius:50%;background:#fef5e166}
#joy.act #knob{transform:scale(.95)}
.read{display:flex;justify-content:space-between;margin-top:10px;color:var(--mute)}
.btn{flex:1;border:0;border-radius:999px;padding:15px 14px;font:600 14px var(--body);box-shadow:var(--key);color:var(--bg);background:var(--red)}
.btn.ghost{background:none;color:inherit;box-shadow:inset 0 0 0 1.5px currentColor}
.btn:active{transform:translateY(1px);box-shadow:inset 0 -1px 0 rgba(0,0,0,.18)}
.btn.ghost:active{box-shadow:inset 0 0 0 1.5px currentColor;background:#ffffff14}
.row{display:flex;gap:8px;align-items:center}
#aim{display:none}
#dial{width:64px;height:64px;border-radius:50%;box-shadow:inset 0 0 0 1.5px var(--bg);position:relative;flex:none}
#needle{position:absolute;left:50%;top:8px;width:4px;height:24px;margin-left:-2px;border-radius:2px;background:var(--red);transform-origin:50% 24px}
#dial:after{content:"";position:absolute;left:50%;top:50%;width:8px;height:8px;margin:-4px;border-radius:50%;background:var(--bg)}
.big{font-size:44px}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:28px;background:none;margin:6px 0 0}
input[type=range]::-webkit-slider-runnable-track{height:8px;border-radius:99px;background:var(--ink)}
input[type=range]::-moz-range-track{height:8px;border-radius:99px;background:var(--ink)}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:28px;height:28px;margin-top:-10px;border-radius:50%;background:var(--red);box-shadow:0 0 0 2.5px var(--ink),inset 0 -3px 0 rgba(0,0,0,.2)}
input[type=range]::-moz-range-thumb{width:24px;height:24px;border-radius:50%;background:var(--red);border:2.5px solid var(--ink)}
.c-red input[type=range]::-webkit-slider-runnable-track{background:#fef5e1}
.c-red input[type=range]::-webkit-slider-thumb{background:var(--ink);box-shadow:0 0 0 2.5px var(--bg)}
.btn{white-space:nowrap}
.sw{display:flex;gap:8px;justify-content:space-between;margin:4px 2px 6px}
.sw button{width:34px;height:34px;flex:none;border-radius:50%;border:0;box-shadow:0 0 0 2.5px var(--ink),inset 0 -3px 0 rgba(0,0,0,.2)}
.sw button.on{box-shadow:0 0 0 2.5px var(--ink),0 0 0 6px var(--bg)}
.steps li{list-style:none;display:flex;gap:12px;padding:12px 0;border-top:1.5px solid #14141418}
.steps li:first-child{border-top:0}
.steps{padding:0;margin:6px 0 0}
.steps .num{font-family:var(--mono);font-size:12px;padding-top:2px}
.steps p{color:var(--mute);font-size:13px;margin:3px 0 10px}
.tog{display:flex;align-items:center;gap:8px;font-weight:600;font-size:14px}
.tog input{appearance:none;-webkit-appearance:none;width:46px;height:26px;border-radius:99px;background:var(--sand);box-shadow:inset 0 0 0 1.5px var(--ink);position:relative;margin:0;transition:background .15s}
.tog input:after{content:"";position:absolute;top:4px;left:4px;width:18px;height:18px;border-radius:50%;background:var(--ink);transition:transform .15s}
.tog input:checked{background:var(--red)}
.tog input:checked:after{transform:translateX(20px);background:var(--bg)}
summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center}
summary::-webkit-details-marker{display:none}
summary .disp{font-size:24px}
details[open] summary .pl{transform:rotate(45deg)}
.pl{font:700 22px var(--body);transition:transform .15s}
footer{text-align:center;color:var(--mute);padding:6px 0 0}
@keyframes blink{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
#eyes{animation:blink 4.2s infinite;transform-origin:52px 48px}
@keyframes talk{0%,100%{transform:scaleY(1)}30%{transform:scaleY(.35)}60%{transform:scaleY(1.25)}}
#mouth{transform-origin:52px 70px;transition:opacity .2s}
#mouth.talk{animation:talk .45s infinite}
#mouth.off{opacity:.15}
.sub{display:flex;justify-content:space-between;align-items:center;margin:14px 0 6px}
.seg.mini{background:#0000002a;margin:0;padding:3px}
.seg.mini button{color:var(--bg);padding:7px 12px;font-size:13px}
.seg.mini button.on{background:var(--bg);color:var(--ink)}
.bt-ico{width:52px;height:52px;border-radius:50%;flex:none;display:grid;place-items:center;background:#fef5e11f;box-shadow:inset 0 0 0 1.5px var(--bg);position:relative}
.bt-ico svg{width:24px;height:24px}
#btcard.busy .bt-ico:after{content:"";position:absolute;inset:-5px;border-radius:50%;box-shadow:0 0 0 2px var(--bg);animation:ping 1.2s infinite}
@keyframes ping{0%{transform:scale(.85);opacity:1}100%{transform:scale(1.3);opacity:0}}
#btcard.ok .bt-ico{background:var(--bg);color:var(--blue)}
#btcard.ok .bt-ico:before{content:"";position:absolute;right:1px;top:1px;width:12px;height:12px;border-radius:50%;background:#1f9d55;box-shadow:0 0 0 2.5px var(--blue)}
.stage{position:relative}
.stage.locked #joy{opacity:.35;filter:grayscale(1)}
.lock{display:none;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);background:var(--ink);color:var(--bg);padding:10px 16px;border-radius:999px;pointer-events:none;white-space:nowrap}
.stage.locked .lock{display:block}
@keyframes nudge{0%,100%{transform:none}25%{transform:translateX(-7px)}75%{transform:translateX(7px)}}
.nudge{animation:nudge .28s 2}
</style></head><body>
<div class="bar mono" id="bar">Connect phone to Wi-Fi "LIK"</div>
<header><div class="logo disp">LIK<i></i></div>
 <div class="pill mono" id="st"><b></b><span id="sttxt">Offline</span></div></header>
<main>
<section class="hero">
 <div><div class="mono"><span class="num">&#9679;</span> Pocket robot &middot; ESP32-C3</div>
  <h1 class="disp" style="margin-top:8px">Roll<br>any<br><span>way.</span></h1>
  <p id="lead">Drag the stick. Let go and it stops.</p></div>
 <svg id="pet" viewBox="0 0 104 104" aria-hidden="true">
  <circle cx="52" cy="54" r="44" fill="#fff9ec" stroke="#141414" stroke-width="3"/>
  <path d="M12 58a40 40 0 0 0 80 0" fill="none" stroke="#14141422" stroke-width="3"/>
  <g id="eyes"><g id="look"><circle id="eL" cx="38" cy="46" r="8" fill="#33d1ff"/><circle id="eR" cx="66" cy="46" r="8" fill="#33d1ff"/>
  <circle cx="35" cy="43" r="2.4" fill="#fff"/><circle cx="63" cy="43" r="2.4" fill="#fff"/></g></g>
  <path id="mouth" d="M40 66 Q52 76 64 66" fill="none" stroke="#33d1ff" stroke-width="5" stroke-linecap="round"/>
  <ellipse cx="52" cy="100" rx="26" ry="3" fill="#14141422"/>
 </svg>
</section>

<div class="card c-blue" id="btcard" style="display:none">
 <div class="head"><span class="mono"><span class="num" style="color:#fef5e1">00</span> &middot; Bluetooth</span><span class="mono" id="btstate">Not paired</span></div>
 <div class="row" style="gap:14px"><div class="bt-ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 7l10 10-5 5V2l5 5L7 17"/></svg></div>
  <div style="min-width:0;flex:1"><div class="disp" id="bttitle" style="font-size:26px">Pair LIK</div>
  <p id="btmsg" style="font-size:13px;opacity:.85;margin-top:4px">Switch LIK on, keep it close, tap Connect.</p></div></div>
 <button class="btn" id="btgo" style="width:100%;margin-top:14px">Connect</button>
</div>

<div class="seg" role="tablist"><button id="mTank" class="on">Tank</button><button id="mComp" disabled>Compass &middot; gyro</button></div>

<div class="stage" id="stage">
 <div class="lock mono">Connect LIK first</div>
 <div class="head"><span class="mono"><span class="num">01</span> &middot; Drive</span><span class="mono" id="modeTag">Tank mode</span></div>
 <div id="joy"><div class="ax v"></div><div class="ax h"></div>
  <span class="lab" id="lU" style="top:5%;left:50%;transform:translateX(-50%)">FWD</span>
  <span class="lab" id="lD" style="bottom:5%;left:50%;transform:translateX(-50%)">REV</span>
  <span class="lab" id="lL" style="left:5%;top:50%;transform:translateY(-50%)">L</span>
  <span class="lab" id="lR" style="right:5%;top:50%;transform:translateY(-50%)">R</span>
  <div id="knob"></div></div>
 <div class="read mono"><span id="rdL">L +0.00</span><span id="rdH"></span><span id="rdR">R +0.00</span></div>
</div>

<div class="card c-blue" id="aim">
 <div class="head"><span class="mono"><span class="num" style="color:#fef5e1">02</span> &middot; Aim</span><span class="mono" id="hdg">0&deg;</span></div>
 <div class="row" style="gap:14px"><div id="dial"><div id="needle"></div></div>
  <p style="font-size:13px;opacity:.85">Turn the ball until its eyes look <b>away from you</b>, then tap Set forward. Now the stick points where the ball goes.</p></div>
 <div class="row" style="margin-top:14px">
  <button class="btn ghost" id="rotL">&#8634; Turn left</button><button class="btn ghost" id="rotR">Turn right &#8635;</button></div>
 <button class="btn" id="setFwd" style="width:100%;margin-top:8px">Set forward</button>
</div>

<div class="card c-sand">
 <div class="head"><span class="mono"><span class="num">03</span> &middot; Speed</span><span class="disp big" id="spdv">60%</span></div>
 <input type="range" id="spd" min="20" max="100" value="60" aria-label="Speed">
 <div class="read mono" style="margin-top:2px"><span>Chill</span><span>Zoom</span></div>
 <div class="row" style="justify-content:space-between;margin-top:14px;padding-top:12px;border-top:1.5px solid #14141418">
  <div><b>Turbo</b><p style="color:var(--mute);font-size:12px;margin-top:2px">Snappy start, sharper turns</p></div>
  <label class="tog"><input type="checkbox" id="turbo" aria-label="Turbo"></label></div>
</div>

<div class="card c-red">
 <div class="head"><span class="mono"><span class="num">04</span> &middot; Face</span><span class="disp" style="font-size:24px">Glow</span></div>
 <div class="sub"><span class="mono">Eyes</span><span class="mono" id="eyeName">Ice</span>
  <div class="seg mini" id="eo" style="display:none"><button data-v="1" class="on">On</button><button data-v="0">Off</button></div></div>
 <div class="sw" id="sw"></div>
 <div class="sub"><span class="mono">Mouth</span>
  <div class="seg mini" id="ms"><button data-s="0" class="on">Smile</button><button data-s="1">Talk</button><button data-s="2">Off</button></div></div>
 <div class="sw" id="swm"></div>
 <div class="mono" style="margin-top:14px">Brightness</div>
 <input type="range" id="br" min="0" max="255" value="160" aria-label="Eye brightness">
</div>

<details class="card c-line">
 <summary><span><span class="mono"><span class="num">05</span> &middot; Setup</span><br><span class="disp">Wheel check</span></span><span class="pl">+</span></summary>
 <ol class="steps">
  <li><span class="num">01</span><div><b>Left wheel</b><p>Ball open, robot in hand. The top of the wheel must roll towards the eyes.</p>
   <div class="row"><button class="btn" id="tL">Spin left</button><label class="tog"><input type="checkbox" id="invL">Flip</label></div></div></li>
  <li><span class="num">02</span><div><b>Right wheel</b><p>Same check on the other side.</p>
   <div class="row"><button class="btn" id="tR">Spin right</button><label class="tog"><input type="checkbox" id="invR">Flip</label></div></div></li>
  <li><span class="num">03</span><div><b>Close the ball</b><p>Switch on, keep it still for 1 second (gyro calibrates), snap the halves shut.</p></div></li>
 </ol>
</details>
<footer class="mono" id="foot">LIK &middot; 192.168.4.1</footer>
</main>
<script>
const $=id=>document.getElementById(id);
let jx=0,jy=0,active=false,zeros=0,busy=false,raw=false,mode=0,eye='33d1ff';
const buzz=()=>navigator.vibrate&&navigator.vibrate(8);
// ---- transport: Wi-Fi when this page comes from the ball (plain http), Bluetooth when it is the web app
// (https, localhost or a saved file). ?ble / ?wifi force one.
const BLE_SVC='4c494b01-0000-4a6f-7973-7469636b0001',BLE_CMD='4c494b01-0000-4a6f-7973-7469636b0002',
 BLE_ST='4c494b01-0000-4a6f-7973-7469636b0003';
const Q=location.search;
const BLE=/[?&]wifi\b/.test(Q)?false:(window.isSecureContext||/[?&]ble\b/.test(Q));
let chCmd=null,chSt=null,chain=Promise.resolve(),dev=null,userOff=false,linking=false,offMsg='',hideT=0;
const enc=new TextEncoder(),dec=new TextDecoder();
function gatt(fn){const p=chain.then(fn);chain=p.catch(()=>{});return p;}   // one GATT operation at a time
function get(u){return fetch(u,{cache:'no-store'}).catch(()=>{});}
function sendJoy(x,y,r){return BLE?(chCmd?gatt(()=>chCmd.writeValueWithoutResponse(enc.encode('j '+x+' '+y+(r?' r':'')))).catch(()=>{}):Promise.resolve())
 :get('/j?x='+x+'&y='+y+(r?'&raw=1':''));}
function set(q){if(!BLE)return get('/set?'+q);if(chCmd)gatt(()=>chCmd.writeValueWithResponse(enc.encode('s '+q))).catch(()=>{});}
function readStatus(){return BLE?(chSt?gatt(()=>chSt.readValue()).then(v=>JSON.parse(dec.decode(v))):Promise.reject())
 :fetch('/s',{cache:'no-store'}).then(r=>r.json());}

const BT={idle:['Pair LIK','Not paired','Switch LIK on, keep it close, tap Connect.','Connect'],
 pick:['Pick LIK','Searching','Choose "LIK" in the list that pops up.',''],
 busy:['Pairing','Connecting','Talking to LIK...',''],
 ok:['Paired','Connected','Drive away. Stay within about 10 m.','Disconnect'],
 lost:['Lost LIK','Reconnecting','Signal dropped. Trying again...',''],
 err:['Pair LIK','Not paired','','Try again'],
 none:['No Bluetooth','Unavailable','','']};
function btUI(st,msg){const t=BT[st],c=$('btcard'),b=$('btgo');
 c.classList.toggle('busy',st=='pick'||st=='busy'||st=='lost');c.classList.toggle('ok',st=='ok');
 $('bttitle').textContent=t[0];$('btstate').textContent=t[1];$('btmsg').textContent=msg||t[2];
 b.style.display=t[3]?'':'none';b.textContent=t[3];b.classList.toggle('ghost',st=='ok');}
function lockUI(){if(BLE)$('stage').classList.toggle('locked',!chCmd);}
function nudge(){const c=$('btcard');c.classList.remove('nudge');void c.offsetWidth;c.classList.add('nudge');
 c.scrollIntoView({behavior:'smooth',block:'center'});navigator.vibrate&&navigator.vibrate([20,40,20]);}
const BRAVE=!!(navigator.brave&&navigator.brave.isBrave);
const BLOCKED=BRAVE?'Brave blocks Bluetooth. Open brave://flags, turn on "Web Bluetooth API", relaunch Brave. Or use Chrome.'
 :'Bluetooth is blocked for this site. Tap the icon left of the address, Site settings, allow Bluetooth, reload.';
function btErr(e){if(e&&/blocked|permission/i.test(e.message||''))return BLOCKED;
 switch(e&&e.name){
 case 'NotFoundError':return 'No LIK picked. Switch it on, keep it close, try again.';
 case 'SecurityError':return 'Bluetooth is blocked for this page. Allow it in the browser site settings.';
 case 'NotAllowedError':return 'Turn on Bluetooth (and Location on Android), then try again.';
 case 'TimeoutError':case 'NetworkError':return 'LIK did not answer. Move closer, check it is on, try again.';
 default:return 'Bluetooth: '+((e&&e.message)||'failed');}}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
function within(p,ms){return Promise.race([p,wait(ms).then(()=>{const e=new Error('timeout');e.name='TimeoutError';throw e;})]);}
async function attach(){
 const srv=await within(dev.gatt.connect(),10000);
 const svc=await srv.getPrimaryService(BLE_SVC);
 const c=await svc.getCharacteristic(BLE_CMD),s=await svc.getCharacteristic(BLE_ST);
 chain=Promise.resolve();chCmd=c;chSt=s;first=true;btUI('ok');lockUI();buzz();}
function onLost(e){if(e.target!==dev)return;chCmd=chSt=null;lockUI();
 if(userOff){userOff=false;btUI('idle',offMsg||'Disconnected. Tap Connect to drive again.');offMsg='';return;}
 reconnect();}
async function reconnect(){btUI('lost');
 for(const d of [300,1000,2000,3000,5000]){await wait(d);if(chCmd||!dev||userOff)return;try{await attach();return;}catch(_){}}
 if(!chCmd)btUI('err','Lost LIK. Is it switched on and nearby?');}
function btRelease(msg){if(!chCmd||!dev)return;userOff=true;offMsg=msg;try{dev.gatt.disconnect();}catch(_){}}
// LIK talks to one device at a time: a hidden or forgotten tab lets go so a phone can connect
document.addEventListener('visibilitychange',()=>{clearTimeout(hideT);
 if(document.hidden&&chCmd)hideT=setTimeout(()=>btRelease('Let go of LIK while this page was hidden, so another phone can use it. Tap Connect to drive again.'),15000);});
addEventListener('pagehide',()=>btRelease(''));
function useDev(d){if(dev===d)return;dev=d;d.addEventListener('gattserverdisconnected',onLost);}
async function bleConnect(){
 if(chCmd){btRelease('');buzz();return;}
 if(linking)return;linking=true;
 try{
  if(!dev){btUI('pick');
   useDev(await navigator.bluetooth.requestDevice({filters:[{services:[BLE_SVC]},{name:'LIK'}],optionalServices:[BLE_SVC]}));}
  btUI('busy');await attach();
 }catch(e){chCmd=chSt=null;lockUI();
  if(dev){try{dev.gatt.disconnect();}catch(_){}}
  dev=null;   // next tap opens the list again
  btUI('err',btErr(e));}
 finally{linking=false;}}
if(BLE){$('btcard').style.display='';$('btgo').onclick=bleConnect;$('foot').textContent='LIK \u00b7 Bluetooth LE';$('bar').textContent='Tap Connect to pair with LIK';
 const bt=navigator.bluetooth;
 if(!bt)btUI('none',/iPhone|iPad|iPod/.test(navigator.userAgent)
  ?'iPhone Safari cannot use Bluetooth from a web page. Open this page in the Bluefy app, or join Wi-Fi "LIK" and open 192.168.4.1.'
  :'This browser has no Web Bluetooth. Use Chrome on Android or a laptop, or join Wi-Fi "LIK" and open 192.168.4.1.');
 else{btUI('idle');
  if(bt.getAvailability)bt.getAvailability().then(a=>{if(!a&&!chCmd)btUI('err',BRAVE?BLOCKED:'Bluetooth is off on this device. Turn it on, then tap Try again.');}).catch(()=>{});
  if(bt.getDevices)bt.getDevices().then(ds=>{const d=ds.find(x=>x.name=='LIK');
   if(d&&!dev&&!chCmd){useDev(d);btUI('idle','Your LIK is remembered. Tap to reconnect.');$('btgo').textContent='Reconnect';}}).catch(()=>{});}
 lockUI();}

// ---- joystick
const joy=$('joy'),knob=$('knob');
function place(){const r=joy.clientWidth/2,k=knob.clientWidth/2;
 knob.style.left=(r+jx*(r-k-6)-k)+'px';knob.style.top=(r-jy*(r-k-6)-k)+'px';
 $('look').setAttribute('transform','translate('+(jx*5).toFixed(1)+' '+(-jy*4).toFixed(1)+')');}
function fromEvent(e){const b=joy.getBoundingClientRect(),r=b.width/2,k=knob.clientWidth/2;
 let x=(e.clientX-b.left-r)/(r-k-6),y=-(e.clientY-b.top-r)/(r-k-6);const m=Math.hypot(x,y);
 if(m>1){x/=m;y/=m;} jx=x;jy=y;raw=false;place();}
const grab=(el,e)=>{try{el.setPointerCapture(e.pointerId);}catch(_){}};
joy.addEventListener('pointerdown',e=>{if(BLE&&!chCmd){nudge();return;}active=true;joy.classList.add('act');grab(joy,e);buzz();fromEvent(e);});
joy.addEventListener('pointermove',e=>{if(active)fromEvent(e);});
function release(){active=false;joy.classList.remove('act');jx=0;jy=0;zeros=4;place();}
joy.addEventListener('pointerup',release);joy.addEventListener('pointercancel',release);
setInterval(()=>{ if(busy) return;
 if(!active&&!raw&&zeros<=0) return;
 if(!active&&!raw) zeros--;
 busy=true;
 sendJoy(jx.toFixed(2),jy.toFixed(2),raw).finally(()=>busy=false);},50);

// ---- aim (hold to turn in place)
function hold(id,x){const b=$(id);
 b.addEventListener('pointerdown',e=>{grab(b,e);raw=true;jx=x;jy=0;buzz();});
 const up=()=>{raw=false;jx=0;jy=0;zeros=4;};b.addEventListener('pointerup',up);b.addEventListener('pointercancel',up);}
hold('rotL',-0.45);hold('rotR',0.45);
$('setFwd').onclick=()=>{buzz();set('aim=1');};

// ---- mode
const LBL={0:['FWD','REV','L','R'],1:['AWAY','TO ME','LEFT','RIGHT']};
function showMode(m){mode=m;$('mTank').classList.toggle('on',m==0);$('mComp').classList.toggle('on',m==1);
 $('aim').style.display=m==1?'block':'none';$('modeTag').textContent=m==1?'Compass mode':'Tank mode';
 ['lU','lD','lL','lR'].forEach((id,i)=>$(id).textContent=LBL[m][i]);
 $('lead').textContent=m==1?'Push the stick where you want it to roll.':'Drag the stick. Let go and it stops.';}
$('mTank').onclick=()=>{buzz();showMode(0);set('mode=0');};
$('mComp').onclick=()=>{buzz();showMode(1);set('mode=1');};

// ---- speed, eyes, setup
$('spd').oninput=e=>{$('spdv').textContent=e.target.value+'%';};
$('spd').onchange=e=>set('max='+(e.target.value/100).toFixed(2));
$('turbo').onchange=e=>{buzz();set('turbo='+(e.target.checked?1:0));};
const COL=[['33d1ff','Ice'],['ffffff','Snow'],['2ecc71','Mint'],['ffb020','Mango'],['a855f7','Grape'],['ff3355','Angry'],['000000','Sleep']];
function showEye(c){eye=c;const f=c=='000000'?'#2a2a2a':'#'+c;$('eL').setAttribute('fill',f);$('eR').setAttribute('fill',f);
 const n=COL.find(x=>x[0]==c);$('eyeName').textContent=n?n[1]:'#'+c;
 [...$('sw').children].forEach(b=>b.classList.toggle('on',b.dataset.c==c));
 [...$('eo').children].forEach(b=>b.classList.toggle('on',(b.dataset.v=='1')==(c!='000000')));}
COL.forEach(([c,n])=>{const b=document.createElement('button');b.dataset.c=c;b.style.background='#'+c;b.setAttribute('aria-label',n);
 b.onclick=()=>{buzz();showEye(c);set('eye='+c);};$('sw').appendChild(b);});
let mcol='33d1ff',mstyle=0;
function showMouth(c,s){mcol=c;mstyle=s;const m=$('mouth');m.setAttribute('stroke',c=='000000'?'#2a2a2a':'#'+c);
 m.classList.toggle('talk',s==1);m.classList.toggle('off',s==2);
 [...$('swm').children].forEach(b=>b.classList.toggle('on',b.dataset.c==c));
 [...$('ms').children].forEach(b=>b.classList.toggle('on',+b.dataset.s==s));}
COL.filter(x=>x[0]!='000000').forEach(([c,n])=>{const b=document.createElement('button');b.dataset.c=c;b.style.background='#'+c;
 b.setAttribute('aria-label','Mouth '+n);b.onclick=()=>{buzz();showMouth(c,mstyle);set('mouth='+c);};$('swm').appendChild(b);});
[...$('ms').children].forEach(b=>b.onclick=()=>{buzz();showMouth(mcol,+b.dataset.s);set('ms='+b.dataset.s);});
$('br').onchange=e=>set('br='+e.target.value);
// plain 2-pin LEDs (status rgb:0): no colours, just eyes on/off + mouth style
[...$('eo').children].forEach(b=>b.onclick=()=>{buzz();const c=b.dataset.v=='1'?'ffffff':'000000';showEye(c);set('eye='+c);});
function plainFace(){['sw','swm','eyeName'].forEach(id=>$(id).style.display='none');$('eo').style.display='';}
$('tL').onclick=()=>{buzz();set('test=L');};$('tR').onclick=()=>{buzz();set('test=R');};
$('invL').onchange=e=>set('invL='+(e.target.checked?1:0));
$('invR').onchange=e=>set('invR='+(e.target.checked?1:0));

// ---- status
let first=true;
const sgn=v=>(v>=0?'+':'')+Number(v).toFixed(2);
const LINK=BLE?'Bluetooth':'Wi-Fi';
setInterval(()=>{readStatus().then(s=>{
 $('st').classList.add('live');
 $('sttxt').textContent=s.low?'Low battery':(s.vbat>1?s.vbat.toFixed(2)+'V':'Live')+(s.imu?' · Gyro':'');
 $('bar').textContent=s.low?'Battery low - charge me':'Connected over '+LINK+' · have fun';
 $('mComp').disabled=!s.imu;
 $('needle').style.transform='rotate('+(-s.head)+'deg)';$('hdg').textContent=Math.round(s.head)+'°';
 $('rdL').textContent='L '+sgn(s.l);$('rdR').textContent='R '+sgn(s.r);
 if(first){first=false;showMode(s.imu?s.mode:0);$('spd').value=Math.round(s.max*100);$('spdv').textContent=$('spd').value+'%';
  $('br').value=s.br;$('turbo').checked=!!s.turbo;$('invL').checked=!!s.invL;$('invR').checked=!!s.invR;showEye(s.eye);
  if(s.mouth!==undefined)showMouth(s.mouth,s.ms);
  if(s.rgb===0)plainFace();}
 if(s.low){$('eL').setAttribute('fill','#ED4027');$('eR').setAttribute('fill','#ED4027');}
}).catch(()=>{$('st').classList.remove('live');$('sttxt').textContent='Offline';
 $('bar').textContent=BLE?'Tap Connect to pair with LIK':'Connect phone to Wi-Fi "LIK"';});},1000);
showEye(eye);showMouth(mcol,mstyle);place();
</script></body></html>)rawliteral";
