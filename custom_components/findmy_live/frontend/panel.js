// FindMy Live: independent OpenStreetMap panel. No external JavaScript.
class FindMyLivePanel extends HTMLElement {
  constructor() {
    super(); this.attachShadow({mode:'open'}); this.z=12; this.center=[0,0]; this.tiles=new Map(); this.frame=0; this.tileTimeout=0;
    this.selected=null; this.signature=''; this.follow=true; this.built=false;
  }
  set hass(v) { this._hass=v; if(this.isConnected) this.update(); }
  set narrow(v) { this._narrow=v; }
  connectedCallback() {
    if(!this.built) this.build();
    // Remove obsolete map preferences and any API key saved by Beta 4.
    try { localStorage.removeItem('findmy-live-map-v1'); } catch {}
    this.observer=new ResizeObserver(()=>{if(this.follow&&!this.selected)this.fit();this.draw();}); this.observer.observe(this.map); this.update(true);
  }
  disconnectedCallback(){this.observer?.disconnect();cancelAnimationFrame(this.frame);this.frame=0;clearTimeout(this.tileTimeout);this.tileTimeout=0;}
  build(){
    this.built=true;
    this.shadowRoot.innerHTML=`<style>
      :host{display:block;color:var(--primary-text-color);font:400 14px system-ui;background:var(--primary-background-color);min-height:100%;}
      header{height:64px;display:flex;align-items:center;gap:14px;padding:0 20px;border-bottom:1px solid var(--divider-color)}
      h1{font-size:22px;margin:0;font-weight:650} small{color:var(--secondary-text-color)}
      main{display:grid;grid-template-columns: minmax(240px,320px) minmax(0,1fr);gap:16px;padding:16px;box-sizing:border-box}
      .list,.mapbox{background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:16px;overflow:hidden}
      .list{padding:14px;align-self:start} .toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:12px;border-bottom:1px solid var(--divider-color)}
      button{font:inherit;color:inherit;background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:9px;padding:9px 12px;cursor:pointer} button:focus-visible{outline:2px solid var(--primary-color)} button:disabled{opacity:.5;cursor:default}
      .item{display:flex;flex-direction:column;gap:5px;width:100%;text-align:left;margin:8px 0;padding:13px;overflow-wrap:anywhere} .item[aria-pressed=true]{border:2px solid var(--primary-color);padding:12px}
      .map{height:clamp(340px,65vh,720px);position:relative;background:#dce7e7;overflow:hidden;touch-action:none;cursor:grab;isolation:isolate}
      #tiles,#markers{position:absolute;inset:0;pointer-events:none} #tiles{z-index:0} #markers{z-index:2} #markers button{pointer-events:auto}
      .tile{position:absolute;width:256px;height:256px;pointer-events:none;user-select:none} .marker{position:absolute;transform:translate(-50%,-50%);background:#1465d5;color:white;border:2px solid white;padding:7px 10px;box-shadow:0 2px 6px #0005;border-radius:20px;white-space:nowrap;max-width:180px;overflow:hidden;text-overflow:ellipsis;z-index:3}
      .marker.active{background:#087c54;z-index:4} .accuracy{position:absolute;transform:translate(-50%,-50%);border:1px solid #1465d5;background:#1465d525;border-radius:50%;pointer-events:none;z-index:2;box-sizing:border-box}
      .credit{position:absolute;bottom:0;right:0;background:#fff;color:#23303a;padding:3px 6px;font-size:11px;z-index:5} .credit a{color:#1454a0}
      .mapnotice{position:absolute;left:8px;top:8px;right:8px;padding:10px;background:var(--card-background-color);color:var(--primary-text-color);border-radius:8px;z-index:6;pointer-events:none} .mapnotice[hidden]{display:none}
      .detail{padding:12px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}.status{padding:8px 12px;min-height:18px;color:var(--secondary-text-color)} .spacer{flex:1}
      @media(max-width:750px){main{grid-template-columns:1fr;padding:10px}.mapbox{grid-row:1}.map{height:47vh}.list{grid-row:2}}
    </style><header><ha-menu-button></ha-menu-button><div><h1>FindMy Live <small>Map r6</small></h1><small id="subtitle"></small></div></header>
    <main><section class="list"><strong id="devices"></strong><div id="items"></div></section><section class="mapbox"><div class="toolbar"><button id="refresh"></button><button id="all"></button><span class="spacer"></span><button id="zoomout" aria-label="Zoom out">−</button><button id="zoomin" aria-label="Zoom in">+</button><button id="retrymap"></button></div><div class="map" id="map" aria-label="OpenStreetMap"><div id="tiles"></div><div id="markers"></div><div class="credit"><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a></div><div class="mapnotice" id="mapnotice" role="status" hidden></div></div><div class="detail"><span id="details"></span><span class="spacer"></span><button id="ring" disabled></button></div><div class="status" role="status" id="status"></div></section></main>`;
    this.$=id=>this.shadowRoot.getElementById(id); this.map=this.$('map');
    this.$('zoomin').onclick=()=>this.zoom(1); this.$('zoomout').onclick=()=>this.zoom(-1);
    this.$('all').onclick=()=>{this.selected=null;this.follow=true;this.fit();this.update(true);};
    this.$('retrymap').onclick=()=>{for(const tile of this.tiles.values())tile.remove();this.tiles.clear();clearTimeout(this.tileTimeout);this.tileTimeout=0;this.draw();};
    this.$('refresh').onclick=()=>this.refresh(); this.$('ring').onclick=()=>this.ring();
    this.map.addEventListener('wheel',e=>{e.preventDefault();this.zoom(e.deltaY<0?1:-1);},{passive:false});
    this.map.addEventListener('pointerdown',e=>{if(e.target.closest('button,a'))return;this.drag={x:e.clientX,y:e.clientY,center:this.project(...this.center)};this.map.setPointerCapture(e.pointerId);this.follow=false;});
    this.map.addEventListener('pointermove',e=>{if(!this.drag)return;const d=this.drag;this.center=this.unproject(d.center[0]-e.clientX+d.x,d.center[1]-e.clientY+d.y);this.draw();});
    for(const ev of ['pointerup','pointercancel','lostpointercapture'])this.map.addEventListener(ev,()=>this.drag=null);
  }
  t(k){const de=this._hass?.language?.startsWith('de');return ({subtitle:['Last reported positions','Zuletzt gemeldete Standorte'],devices:['Devices','Geräte'],refresh:['Refresh','Aktualisieren'],all:['All devices','Alle Geräte'],tiles:['Street map','Straßenkarte'],grid:['Hide streets','Straßen ausblenden'],ring:['Play sound','Klingeln lassen'],unknown:['No location yet','Noch kein Standort'],none:['Add FindMy Live in Settings → Devices & services.','FindMy Live unter Einstellungen → Geräte & Dienste hinzufügen.'],tilesPrivacy:['OpenStreetMap receives map tile requests for the viewed region. Enable street map?','OpenStreetMap erhält Kartenanfragen zur angezeigten Region. Straßenkarte aktivieren?'],confirm:['Send sound request to this device?','Klingelton an dieses Gerät senden?'],sent:['Sound request sent.','Klingelanfrage gesendet.'],error:['Request failed. Check the integration.','Anfrage fehlgeschlagen. Integration prüfen.'],refreshed:['Refresh requested.','Aktualisierung angefordert.'],offline:['Unavailable · last known position','Nicht verfügbar · letzter Standort'],age:['Last report','Letzte Meldung'],pick:['Select a device','Gerät auswählen'],stale:['Old location','Alter Standort'],retrymap:['Reload map','Karte neu laden'],osmfailed:['Street map tiles could not load. Check browser network access to tile.openstreetmap.org.','Straßenkarte konnte nicht geladen werden. Browser-Netzwerkzugriff auf tile.openstreetmap.org prüfen.'],loading:['Loading map…','Karte wird geladen…'],partialtiles:['Some map tiles failed. Use Reload map.','Einige Kartenkacheln fehlen. Karte neu laden.'],noposition:['No reported device location yet.','Noch kein gemeldeter Gerätestandort.']})[k][de?1:0];}
  update(force=false){
    if(!this._hass||!this.built)return;
    const states=Object.values(this._hass.states);this.points=states.filter(s=>s.entity_id.startsWith('device_tracker.')&&s.attributes.findmy_live_id).map(s=>({id:s.entity_id,key:s.attributes.findmy_live_id,name:s.attributes.findmy_live_name||s.attributes.friendly_name||s.entity_id,kind:s.attributes.findmy_live_kind,lat:s.attributes.latitude,lon:s.attributes.longitude,acc:s.attributes.findmy_live_accuracy,battery:s.attributes.findmy_live_battery,time:s.attributes.findmy_live_observed,state:s.state,ring:states.find(b=>b.entity_id.startsWith('button.')&&b.attributes.findmy_live_id===s.attributes.findmy_live_id)}));
    const sig=JSON.stringify([this._hass.language,this.points]);if(sig===this.signature&&!force)return;this.signature=sig;
    const menu=this.shadowRoot.querySelector('ha-menu-button'); menu.hass=this._hass;menu.narrow=this._narrow;
    for(const k of ['subtitle','devices','refresh','all','ring'])this.$(k).textContent=this.t(k);
    this.$('retrymap').textContent=this.t('retrymap');
    const items=this.$('items');items.replaceChildren();if(!this.points.length)items.textContent=this.t('none');
    for(const p of this.points){const b=document.createElement('button');b.className='item';b.setAttribute('aria-pressed',String(p.id===this.selected));const name=document.createElement('strong');name.textContent=p.name;const meta=document.createElement('small');meta.textContent=[p.kind,p.battery==null?null:p.battery+'%',this.report(p)].filter(Boolean).join(' · ');b.append(name,meta);b.onclick=()=>this.select(p.id);items.append(b);}
    let p=this.points.find(p=>p.id===this.selected);if(!p)this.selected=null;
    if(this.follow){if(p&&this.valid(p))this.center=[p.lat,p.lon];else if(!this.selected)this.fit();}
    this.$('details').textContent=p?`${p.name} · ${this.report(p)}${p.acc!=null?' · ±'+Math.round(p.acc)+' m':''}`:this.t('pick');
    this.$('ring').disabled=!p?.ring||p.ring.state==='unavailable'||p.state==='unavailable';this.$('refresh').disabled=!this.points.length;this.draw();
  }
  report(p){if(p.state==='unavailable')return this.t('offline');if(!this.valid(p))return this.t('unknown');if(!p.time)return this.t('unknown');const d=new Date(p.time);return `${Date.now()-d.getTime()>15*60000?this.t('stale'):this.t('age')}: ${d.toLocaleString(this._hass.language)}`;}
  valid(p){return Number.isFinite(p.lat)&&Number.isFinite(p.lon)&&Math.abs(p.lat)<=90&&Math.abs(p.lon)<=180;}
  select(id){this.selected=id;this.follow=true;this.z=15;this.update(true);}
  project(lat,lon){const n=256*2**this.z,r=Math.max(-85.0511,Math.min(85.0511,lat))*Math.PI/180;return [(lon+180)/360*n,(1-Math.asinh(Math.tan(r))/Math.PI)/2*n];}
  unproject(x,y){const n=256*2**this.z;return [Math.atan(Math.sinh(Math.PI*(1-2*Math.max(0,Math.min(n,y))/n)))*180/Math.PI,((x/n*360)%360+360)%360-180];}
  fit(){const ps=(this.points||[]).filter(p=>this.valid(p));if(!ps.length){const config=this._hass?.config;if(Number.isFinite(config?.latitude)&&Number.isFinite(config?.longitude)){this.center=[config.latitude,config.longitude];this.z=12;}else{this.center=[0,0];this.z=2;}return;}this.center=[ps.reduce((s,p)=>s+p.lat,0)/ps.length,ps.reduce((s,p)=>s+p.lon,0)/ps.length];this.z=ps.length===1?15:16;while(this.z>2){const c=this.project(...this.center);if(ps.every(p=>{const q=this.project(p.lat,p.lon);return Math.abs(q[0]-c[0])<Math.max(80,this.map.clientWidth/2-100)&&Math.abs(q[1]-c[1])<Math.max(70,this.map.clientHeight/2-70)}))break;this.z--;}}
  zoom(delta){this.follow=false;this.z=Math.max(2,Math.min(19,this.z+delta));this.draw();}
  draw(){
    if(!this.isConnected||!this.map||!this.points)return;
    if(this.frame)return;
    this.frame=requestAnimationFrame(()=>{this.frame=0;this.renderMap();});
  }
  renderMap(){
    const w=this.map.clientWidth,h=this.map.clientHeight;if(!w||!h)return;
    const [cx,cy]=this.project(...this.center),left=cx-w/2,top=cy-h/2,world=2**this.z;
    const layer=this.$('tiles'),overlay=this.$('markers'),needed=new Set();
    // Request only visible tiles, retain existing images during panning and state updates.
    for(let y=Math.floor(top/256);y<=Math.floor((top+h-1)/256);y++){
      if(y<0||y>=world)continue;
      for(let x=Math.floor(left/256);x<=Math.floor((left+w-1)/256);x++){
        const key=`${this.z}/${x}/${y}`;needed.add(key);
        let img=this.tiles.get(key);
        if(!img){
          img=document.createElement('img');img.className='tile';img.alt='';img.draggable=false;
          img.dataset.state='loading';img.dataset.started=String(Date.now());
          img.onload=()=>{img.dataset.state='loaded';this.tileStatus();};
          img.onerror=()=>{img.dataset.state='error';this.tileStatus();};
          img.referrerPolicy='strict-origin-when-cross-origin';
          this.tiles.set(key,img);layer.append(img);
          img.src=`https://tile.openstreetmap.org/${this.z}/${((x%world)+world)%world}/${y}.png`;
        }
        img.style.left=(x*256-left)+'px';img.style.top=(y*256-top)+'px';
      }
    }
    for(const [key,img] of this.tiles)if(!needed.has(key)){img.remove();this.tiles.delete(key);}
    overlay.replaceChildren();
    for(const p of this.points.filter(p=>this.valid(p))){
      let [x,y]=this.project(p.lat,p.lon);const span=256*world;
      x+=Math.round((cx-x)/span)*span;x-=left;y-=top;
      if(x<-100||x>w+100||y<-50||y>h+50)continue;
      if(p.acc>0){const d=Math.min(3000,2*p.acc/(Math.max(.01,Math.cos(p.lat*Math.PI/180))*40075016/span));const circle=document.createElement('div');circle.className='accuracy';Object.assign(circle.style,{left:x+'px',top:y+'px',width:d+'px',height:d+'px'});overlay.append(circle);}
      const marker=document.createElement('button');marker.className='marker'+(p.id===this.selected?' active':'');marker.textContent=p.name;marker.title=this.report(p);Object.assign(marker.style,{left:x+'px',top:y+'px'});marker.onclick=()=>this.select(p.id);overlay.append(marker);
    }
    this.tileStatus();
  }
  tileStatus(){
    clearTimeout(this.tileTimeout);this.tileTimeout=0;
    if(!this.isConnected)return;
    const states=[...this.tiles.values()].map(img=>img.dataset.state==='loading'&&Date.now()-Number(img.dataset.started)>15000?'error':img.dataset.state);
    let message='';
    if(states.length&&states.every(s=>s==='error'))message=this.t('osmfailed');
    else if(states.includes('loading')&&!states.includes('loaded')){message=this.t('loading');this.tileTimeout=setTimeout(()=>this.tileStatus(),1000);}
    else if(states.includes('error'))message=this.t('partialtiles');
    else if(!this.points.some(p=>this.valid(p)))message=this.t('noposition');
    const notice=this.$('mapnotice');notice.textContent=message;notice.hidden=!message;
  }
  async refresh(){try{const accounts=new Map();for(const p of this.points)accounts.set(this._hass.states[p.id].attributes.findmy_live_account,p.id);await this._hass.callService('homeassistant','update_entity',{entity_id:[...accounts.values()]});this.$('status').textContent=this.t('refreshed');}catch{this.$('status').textContent=this.t('error');}}
  async ring(){const p=this.points.find(p=>p.id===this.selected);if(!p?.ring||!confirm(this.t('confirm')))return;try{await this._hass.callService('button','press',{entity_id:p.ring.entity_id});this.$('status').textContent=this.t('sent');}catch{this.$('status').textContent=this.t('error');}}
}
if(!customElements.get('findmy-live-panel-r6'))customElements.define('findmy-live-panel-r6',FindMyLivePanel);
