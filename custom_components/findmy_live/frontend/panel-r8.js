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
      :host{display:block;min-height:100%;font:400 14px var(--paper-font-body1_-_font-family,system-ui,sans-serif);color:var(--primary-text-color,#202124);background:var(--primary-background-color,#f4f5f7);--surface:var(--card-background-color,#fff);--line:var(--divider-color,#dce1e6);--muted:var(--secondary-text-color,#69737e);--accent:var(--primary-color,#1976d2);--soft:color-mix(in srgb,var(--accent) 10%,var(--surface));--ink:var(--primary-text-color,#202124)}
      *{box-sizing:border-box}
      header{min-height:76px;padding:14px 24px;display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--line);background:var(--surface)}
      .brand{width:42px;height:42px;display:grid;place-items:center;border-radius:12px;background:var(--soft);color:var(--accent);flex:none}
      ha-icon{--mdc-icon-size:20px;flex-shrink:0} .brand ha-icon{--mdc-icon-size:26px}
      .heading{min-width:0;flex:1} .heading-line{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
      h1,h2,p{margin:0} h1{font-size:23px;font-weight:650;letter-spacing:-.4px;line-height:1.3}
      h2{font-size:16px;font-weight:650} small{color:var(--muted);font-size:12px;line-height:1.5}
      .version{font-size:10px;font-weight:600;color:var(--muted);border:1px solid var(--line);border-radius:5px;padding:2px 6px}
      .headstatus{display:flex;align-items:center;gap:7px;font-size:12px;color:var(--muted)} .dot{width:8px;height:8px;border-radius:50%;background:var(--muted);flex:none} .dot.reported{background:#31855b}
      main{display:grid;grid-template-columns:minmax(235px,290px) minmax(0,1fr);align-items:stretch;gap:16px;padding:18px 22px;max-width:1800px;margin:0 auto}
      .list,.mapbox,.detail{background:var(--surface);border:1px solid var(--line);border-radius:14px;min-width:0}
      .list{padding:16px;display:flex;flex-direction:column;gap:14px}
      .listhead{display:flex;align-items:center;gap:8px} .count{font-size:12px;color:var(--muted);background:var(--primary-background-color,#f4f5f7);padding:3px 8px;border-radius:6px;min-width:24px;text-align:center}
      #items{display:flex;flex-direction:column;gap:9px} .empty{color:var(--muted);line-height:1.5;padding:12px 0}
      button{font:inherit;font-weight:500;line-height:1.3;min-height:40px;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:9px 13px;cursor:pointer;display:inline-flex;align-items:center;justify-content:center;gap:8px}
      button:hover:not(:disabled){background:var(--soft)} button:focus-visible{outline:2px solid var(--accent);outline-offset:2px} button:disabled{opacity:.5;cursor:default} button[hidden]{display:none}
      .item{display:flex;align-items:flex-start;justify-content:flex-start;gap:11px;width:100%;text-align:left;padding:12px;background:var(--surface);min-width:0}
      .item[aria-pressed=true]{border-color:var(--accent);background:var(--soft);box-shadow:inset 3px 0 var(--accent)}
      .deviceicon{width:40px;height:44px;background:var(--primary-background-color,#f4f5f7);border:1px solid var(--line);border-radius:9px;display:grid;place-items:center;color:var(--muted);flex:none}
      .item[aria-pressed=true] .deviceicon{color:var(--accent);border-color:var(--accent)}
      .deviceicon ha-icon{--mdc-icon-size:25px} .devicecopy{flex:1;min-width:0;display:flex;flex-direction:column;gap:4px} .devicecopy strong{font-size:14px;font-weight:650;overflow-wrap:anywhere}
      .model{overflow-wrap:anywhere;color:var(--muted);font-size:12px}.batteryrow{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--muted);margin:3px 0}
      .battery{width:25px;height:11px;border:1px solid currentColor;border-radius:3px;position:relative;padding:1px;margin-right:2px;flex:none}.battery:after{content:'';position:absolute;right:-4px;top:3px;width:2px;height:3px;background:currentColor;border-radius:0 1px 1px 0}
      .batteryfill{display:block;height:100%;border-radius:1px;background:currentColor}.battery.good{color:#389361}.battery.low{color:#cb6554}
      .report{display:flex;align-items:flex-start;gap:5px;font-size:11px;line-height:1.5;color:var(--muted);overflow-wrap:anywhere}.report ha-icon{--mdc-icon-size:13px;margin-top:1px}
      .workspace{min-width:0;display:flex;flex-direction:column;gap:12px}
      .mapbox{padding:12px;overflow:hidden}
      .toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:0 0 12px}.spacer{flex:1}
      .toolbar button[aria-pressed=true]{background:var(--soft);color:var(--accent);border-color:var(--accent)}
      .map{height:clamp(360px,calc(100dvh - 265px),850px);position:relative;background:#dce7e7;overflow:hidden;touch-action:none;cursor:grab;isolation:isolate;border-radius:9px;border:1px solid var(--line)}
      .map:active{cursor:grabbing} #tiles,#markers{position:absolute;inset:0;pointer-events:none} #tiles{z-index:0} #markers{z-index:2} #markers button{pointer-events:auto}
      .tile{position:absolute;width:256px;height:256px;pointer-events:none;user-select:none}
      .marker{position:absolute;transform:translate(-50%,-50%);background:#1769c2;color:white;border:2px solid white;padding:6px 10px;box-shadow:0 1px 4px #0005;border-radius:18px;white-space:nowrap;max-width:180px;min-height:30px;overflow:hidden;text-overflow:ellipsis;display:block;font-size:12px;z-index:3}
      .marker:hover:not(:disabled),.marker.active{background:#114b90;color:#fff}.marker.active{z-index:4;border-color:#fff;outline:2px solid #1769c2}
      .accuracy{position:absolute;transform:translate(-50%,-50%);border:1px solid #1465d5;background:#1465d518;border-radius:50%;pointer-events:none;z-index:2}
      .mapcontrols{position:absolute;right:12px;top:12px;display:flex;flex-direction:column;gap:7px;z-index:7}
      .zoomgroup{display:flex;flex-direction:column;border-radius:9px;overflow:hidden;box-shadow:0 1px 6px #0003}
      .mapcontrols button{width:42px;height:42px;padding:0;min-height:42px;border-radius:8px;box-shadow:0 1px 4px #0002}
      .zoomgroup button{border-radius:0;box-shadow:none}.zoomgroup button+button{border-top:0}
      .credit{position:absolute;bottom:0;right:0;background:#fffffff2;color:#23303a;padding:3px 6px;font-size:10px;z-index:5;border-radius:5px 0 0 0}.credit a{color:#1454a0}
      .mapnotice{position:absolute;left:12px;top:12px;right:66px;padding:10px;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:8px;z-index:6;pointer-events:none;font-size:12px}.mapnotice[hidden]{display:none}
      .detail{padding:16px;display:flex;align-items:center;gap:16px;flex-wrap:wrap;min-height:84px}
      #details{flex:1;display:flex;align-items:center;gap:18px;min-width:0;flex-wrap:wrap}
      .detailidentity{display:flex;align-items:center;gap:10px;min-width:120px}.detailidentity strong{font-size:15px;overflow-wrap:anywhere}.detailidentity>div:last-child{display:flex;flex-direction:column;gap:3px;min-width:0}
      .detailstat{display:flex;flex-direction:column;gap:5px;border-left:1px solid var(--line);padding-left:16px;min-width:0}.detailstat strong{font-size:13px;font-weight:550;overflow-wrap:anywhere}
      .primary{background:var(--accent);border-color:transparent;color:var(--text-primary-color,#fff);font-weight:600}.primary:hover:not(:disabled){background:var(--accent);filter:brightness(.92)}
      .status{color:var(--muted);font-size:12px;line-height:1.5;min-height:0;padding:0 3px;overflow-wrap:anywhere}.status:empty{display:none}
      @media(max-width:850px){main{grid-template-columns:1fr;padding:12px;gap:12px}.workspace{grid-row:1}.list{grid-row:2}.map{height:clamp(300px,52vh,560px)}#items{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}header{padding:12px}.headstatus{display:none}.detail{padding:12px;gap:12px}}
      @media(max-width:460px){main{padding:8px}h1{font-size:20px}.brand{display:none}.mapbox{padding:8px}.toolbar{gap:6px}.toolbar button{font-size:12px;padding:8px}.toolbar .spacer{display:none}.detailstat{border:0;padding:0}.detail{align-items:flex-start}.detail #ring{width:100%}#items{grid-template-columns:1fr}}

      /* Flat dashboard: continuous sidebar, compact toolbar, full-width map. */
      :host{--panel:color-mix(in srgb,var(--surface) 92%,var(--ink));--soft:color-mix(in srgb,var(--accent) 9%,var(--panel))}
      header{min-height:70px;padding:12px 20px;gap:14px}
      .brand{width:34px;height:40px;background:transparent;border-radius:0}
      .brand ha-icon{--mdc-icon-size:30px}
      h1{font-size:21px;letter-spacing:-.3px}.version{background:var(--panel);border:0;border-radius:7px;padding:3px 8px}
      .headstatus{margin-right:6px}
      .head-actions{display:flex;align-items:center;gap:8px}.head-actions button,.head-actions a{width:40px;height:40px;display:grid;place-items:center;background:transparent;border:0;color:var(--ink);border-radius:8px;text-decoration:none;cursor:pointer;padding:0}
      .head-actions button:hover,.head-actions a:hover{background:var(--soft)}.head-actions a:focus-visible{outline:2px solid var(--accent)}
      main{grid-template-columns: minmax(240px,280px) minmax(0,1fr);gap:16px;padding:16px;max-width:none;min-height:calc(100dvh - 70px)}
      .list{background:transparent;border:0;padding:8px 0;gap:16px}
      .listhead{padding:0 2px;justify-content:space-between}h2{font-size:17px}
      .count{background:var(--panel);border-radius:7px}
      .item{border-radius:10px;background:var(--panel);padding:13px 12px;gap:12px}
      .item[aria-pressed=true]{background:var(--soft);box-shadow:none;border-color:var(--accent)}
      .item .deviceicon{background:transparent;border:0;width:30px;height:36px;color:var(--ink)}
      .item[aria-pressed=true] .deviceicon{color:var(--accent)}
      .devicecopy{gap:4px}.devicecopy strong{font-size:15px}.model{font-size:12px}
      .report{font-size:11px}.batteryrow{margin:2px 0}
      .workspace{gap:12px}.mapbox{padding:0;border-radius:12px;background:var(--surface)}
      .toolbar{padding:10px;gap:9px}.toolbar button{background:var(--panel);border-color:var(--line)}
      .toolbar button[aria-pressed=true]{background:var(--soft)}
      .map{height:clamp(360px,calc(100dvh - 234px),1200px);border:0;border-top:1px solid var(--line);border-radius:0 0 11px 11px}
      .detail{padding:14px 16px;min-height:88px;border-radius:12px;gap:18px}
      #details{gap:15px}.detailidentity{gap:12px}.detailidentity .deviceicon{width:42px;height:42px;background:var(--panel)}
      .detailstat{border:0;padding:0;gap:4px}.detailidentity{border-right:1px solid var(--line);padding-right:16px}
      .detailstat .report{font-size:12px}.detailstat .batteryrow{font-size:13px}
      .locrow{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:12px;line-height:1.4;overflow-wrap:anywhere}
      .locrow ha-icon{--mdc-icon-size:17px}.primary{padding:12px 18px;min-height:44px;border-radius:9px}
      dialog{max-width:min(440px,calc(100vw - 32px));border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);padding:22px}
      dialog::backdrop{background:#0007}dialog p{margin:12px 0;line-height:1.6;color:var(--muted)}dialog button{margin-top:8px}
      @media(max-width:850px){main{grid-template-columns:1fr;min-height:0;padding:12px}.list{padding:4px 0}.map{height:clamp(300px,52vh,560px)}.headstatus{display:none}.detailidentity{border:0;padding:0}}
      @media(max-width:460px){header{padding:8px 10px;gap:8px}.head-actions{gap:2px}.head-actions button,.head-actions a{width:34px}.brand{display:none}.mapbox{padding:0}.toolbar{padding:8px;gap:6px}.detail{padding:12px;gap:10px}}
    </style>
    <header><ha-menu-button></ha-menu-button><div class="brand"><ha-icon icon="mdi:map-marker-radius-outline"></ha-icon></div><div class="heading"><div class="heading-line"><h1>FindMy Live</h1><span class="version">r8</span></div><small id="subtitle"></small></div><div class="headstatus"><span class="dot" id="head-dot"></span><span id="head-status"></span></div><div class="head-actions"><button id="help" type="button" aria-label="Info"><ha-icon icon="mdi:help-circle-outline"></ha-icon></button><a id="settings" href="/config/integrations" aria-label="Settings"><ha-icon icon="mdi:cog-outline"></ha-icon></a></div></header>
    <main>
      <section class="list"><div class="listhead"><h2 id="devices"></h2><span class="count" id="count"></span></div><div id="items"></div></section>
      <section class="workspace">
        <section class="mapbox"><div class="toolbar"><button id="refresh"><ha-icon icon="mdi:refresh"></ha-icon><span id="refresh-label"></span></button><button id="all"><ha-icon icon="mdi:map-marker-multiple-outline"></ha-icon><span id="all-label"></span></button><span class="spacer"></span><button id="retrymap"><ha-icon icon="mdi:map-outline"></ha-icon><span id="retrymap-label"></span></button></div>
        <div class="map" id="map" aria-label="OpenStreetMap"><div id="tiles"></div><div id="markers"></div><div class="mapcontrols"><div class="zoomgroup"><button id="zoomin" aria-label="Zoom in"><ha-icon icon="mdi:plus"></ha-icon></button><button id="zoomout" aria-label="Zoom out"><ha-icon icon="mdi:minus"></ha-icon></button></div><button id="focusmap" aria-label="Center map"><ha-icon icon="mdi:crosshairs-gps"></ha-icon></button></div><div class="credit"><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a></div><div class="mapnotice" id="mapnotice" role="status" hidden></div></div></section>
        <section class="detail"><div id="details"></div><button id="ring" class="primary" disabled><ha-icon icon="mdi:bell-ring-outline"></ha-icon><span id="ring-label"></span></button></section>
        <div class="status" role="status" id="status"></div>
      </section>
    </main><dialog id="info"><h2 id="info-title"></h2><p id="info-copy"></p><button id="info-close"></button></dialog>`;
    this.$=id=>this.shadowRoot.getElementById(id); this.map=this.$('map');
    this.$('zoomin').onclick=()=>this.zoom(1); this.$('zoomout').onclick=()=>this.zoom(-1);
    this.$('all').onclick=()=>{this.selected=null;this.follow=true;this.fit();this.update(true);};
    this.$('retrymap').onclick=()=>{for(const tile of this.tiles.values())tile.remove();this.tiles.clear();clearTimeout(this.tileTimeout);this.tileTimeout=0;this.draw();};
    this.$('focusmap').onclick=()=>{this.follow=true;if(this.selected)this.select(this.selected);else{this.fit();this.update(true);}};
    this.$('help').onclick=()=>this.$('info').showModal();this.$('info-close').onclick=()=>this.$('info').close();
    this.$('refresh').onclick=()=>this.refresh(); this.$('ring').onclick=()=>this.ring();
    this.map.addEventListener('wheel',e=>{e.preventDefault();this.zoom(e.deltaY<0?1:-1);},{passive:false});
    this.map.addEventListener('pointerdown',e=>{if(e.target.closest('button,a'))return;this.drag={x:e.clientX,y:e.clientY,center:this.project(...this.center)};this.map.setPointerCapture(e.pointerId);this.follow=false;});
    this.map.addEventListener('pointermove',e=>{if(!this.drag)return;const d=this.drag;this.center=this.unproject(d.center[0]-e.clientX+d.x,d.center[1]-e.clientY+d.y);this.draw();});
    for(const ev of ['pointerup','pointercancel','lostpointercapture'])this.map.addEventListener(ev,()=>this.drag=null);
  }
  t(k){const de=this._hass?.language?.startsWith('de');return ({subtitle:['Last reported positions','Zuletzt gemeldete Standorte'],devices:['Devices','Geräte'],refresh:['Refresh','Aktualisieren'],all:['All devices','Alle Geräte'],tiles:['Street map','Straßenkarte'],grid:['Hide streets','Straßen ausblenden'],ring:['Play sound','Klingeln lassen'],unknown:['No location yet','Noch kein Standort'],none:['Add FindMy Live in Settings → Devices & services.','FindMy Live unter Einstellungen → Geräte & Dienste hinzufügen.'],tilesPrivacy:['OpenStreetMap receives map tile requests for the viewed region. Enable street map?','OpenStreetMap erhält Kartenanfragen zur angezeigten Region. Straßenkarte aktivieren?'],confirm:['Send sound request to this device?','Klingelton an dieses Gerät senden?'],sent:['Sound request sent.','Klingelanfrage gesendet.'],error:['Request failed. Check the integration.','Anfrage fehlgeschlagen. Integration prüfen.'],refreshed:['Refresh requested.','Aktualisierung angefordert.'],offline:['Unavailable · last known position','Nicht verfügbar · letzter Standort'],age:['Last report','Letzte Meldung'],pick:['Select a device','Gerät auswählen'],stale:['Old location','Alter Standort'],retrymap:['Reload map','Karte neu laden'],osmfailed:['Street map tiles could not load. Check browser network access to tile.openstreetmap.org.','Straßenkarte konnte nicht geladen werden. Browser-Netzwerkzugriff auf tile.openstreetmap.org prüfen.'],loading:['Loading map…','Karte wird geladen…'],partialtiles:['Some map tiles failed. Use Reload map.','Einige Kartenkacheln fehlen. Karte neu laden.'],noposition:['No reported device location yet.','Noch kein gemeldeter Gerätestandort.'],reported:['Devices with a reported location','Geräte mit gemeldetem Standort'],battery:['Battery','Akku'],accuracy:['Accuracy','Genauigkeit'],focus:['Center map','Karte zentrieren'],zin:['Zoom in','Vergrößern'],zout:['Zoom out','Verkleinern'],refreshing:['Refreshing…','Wird aktualisiert…'],notavailable:['Not available','Nicht verfügbar'],help:['About FindMy Live','Über FindMy Live'],settings:['Integration settings','Integrationseinstellungen'],close:['Close','Schließen'],infocopy:['The map shows last reported locations, not continuous GPS. OpenStreetMap receives map tile requests. Imported AirTag reports must be updated manually.','Die Karte zeigt zuletzt gemeldete Standorte, keine kontinuierliche GPS-Ortung. OpenStreetMap erhält Kartenkachelanfragen. Importierte AirTag-Berichte müssen manuell aktualisiert werden.'],location:['Location','Standort']})[k][de?1:0];}
  update(force=false){
    if(!this._hass||!this.built)return;
    const states=Object.values(this._hass.states);this.points=states.filter(s=>s.entity_id.startsWith('device_tracker.')&&s.attributes.findmy_live_id).map(s=>({id:s.entity_id,key:s.attributes.findmy_live_id,name:s.attributes.findmy_live_name||s.attributes.friendly_name||s.entity_id,kind:s.attributes.findmy_live_kind,lat:s.attributes.latitude,lon:s.attributes.longitude,acc:s.attributes.findmy_live_accuracy,battery:s.attributes.findmy_live_battery,time:s.attributes.findmy_live_observed,state:s.state,ring:states.find(b=>b.entity_id.startsWith('button.')&&b.attributes.findmy_live_id===s.attributes.findmy_live_id)}));
    const sig=JSON.stringify([this._hass.language,this.points]);if(sig===this.signature&&!force)return;this.signature=sig;
    const menu=this.shadowRoot.querySelector('ha-menu-button'); menu.hass=this._hass;menu.narrow=this._narrow;
    for(const k of ['subtitle','devices'])this.$(k).textContent=this.t(k);
    for(const k of ['refresh','all','ring','retrymap'])this.$(k+'-label').textContent=this.t(k);
    for(const [id,key] of [['focusmap','focus'],['zoomin','zin'],['zoomout','zout']]){this.$(id).title=this.t(key);this.$(id).setAttribute('aria-label',this.t(key));}
    for(const k of ['help','settings']){this.$(k).title=this.t(k);this.$(k).setAttribute('aria-label',this.t(k));}
    this.$('info-title').textContent=this.t('help');this.$('info-copy').textContent=this.t('infocopy');this.$('info-close').textContent=this.t('close');
    let p=this.points.find(point=>point.id===this.selected);
    if(!p)this.selected=null;
    this.$('all').setAttribute('aria-pressed',String(!this.selected));
    this.$('count').textContent=String(this.points.length);
    const reported=this.points.filter(point=>this.valid(point)).length;
    this.$('head-status').textContent=reported+'/'+this.points.length+' '+this.t('reported');
    this.$('head-dot').classList.toggle('reported',reported>0);
    const items=this.$('items');items.replaceChildren();
    if(!this.points.length)items.append(this.el('p','empty',this.t('none')));
    for(const point of this.points){
      const button=this.el('button','item');button.setAttribute('aria-pressed',String(point.id===this.selected));
      const body=this.el('div','devicecopy');body.append(this.el('strong','',point.name),this.el('span','model',point.kind||'Apple'));
      body.append(this.batteryRow(point),this.reportRow(point));button.append(this.deviceIcon(point),body);button.onclick=()=>this.select(point.id);items.append(button);
    }
    if(this.follow){if(p&&this.valid(p))this.center=[p.lat,p.lon];else if(!this.selected)this.fit();}
    const detail=this.$('details');detail.replaceChildren();
    if(p){
      const identity=this.el('div','detailidentity'),copy=this.el('div','');
      copy.append(this.el('strong','',p.name),this.el('small','',p.kind||'Apple'));identity.append(this.deviceIcon(p),copy);
      const battery=this.el('div','detailstat');battery.append(this.el('small','',this.t('battery')),this.batteryRow(p));
      const report=this.el('div','detailstat');report.append(this.reportRow(p));
      detail.append(identity,battery,report);
      if(this.valid(p)){const location=this.el('span','locrow');location.append(this.icon('mdi:map-marker-outline'),this.el('span','',this.locationText(p)));detail.append(location);}
      if(Number.isFinite(p.acc)){const accuracy=this.el('div','detailstat');accuracy.append(this.el('small','',this.t('accuracy')),this.el('strong','','± '+Math.round(p.acc)+' m'));detail.append(accuracy);}
    }else detail.append(this.el('span','empty',this.t('pick')));
    this.$('ring').disabled=!p?.ring||p.ring.state==='unavailable'||p.state==='unavailable';
    this.$('ring').hidden=!p;this.$('refresh').disabled=!this.points.length||!!this.refreshing;this.draw();
  }
  el(tag,cls='',value){const node=document.createElement(tag);if(cls)node.className=cls;if(value!==undefined)node.textContent=String(value);return node;}
  icon(name){const node=this.el('ha-icon');node.setAttribute('icon',name);node.setAttribute('aria-hidden','true');return node;}
  deviceIcon(p){
    const type=String(p.kind||'').toLowerCase();
    const icon=type.includes('watch')?'mdi:watch-variant':type.includes('ipad')||type.includes('tablet')?'mdi:tablet':type.includes('mac')?'mdi:laptop':type.includes('airtag')?'mdi:map-marker-outline':type.includes('airpod')?'mdi:headphones':'mdi:cellphone';
    const node=this.el('span','deviceicon');node.append(this.icon(icon));return node;
  }
  batteryRow(p){
    const row=this.el('span','batteryrow');
    if(!Number.isFinite(p.battery)){row.textContent=this.t('battery')+': –';return row;}
    const level=Math.max(0,Math.min(100,Math.round(p.battery)));
    const meter=this.el('span','battery '+(level<=20?'low':'good'));meter.setAttribute('aria-hidden','true');
    const fill=this.el('span','batteryfill');fill.style.width=level+'%';meter.append(fill);
    row.append(meter,this.el('span','',level+' %'));return row;
  }
  locationText(p){return this.valid(p)?p.lat.toFixed(5)+', '+p.lon.toFixed(5):this.t('unknown');}
  reportRow(p){const row=this.el('span','report');row.append(this.icon('mdi:clock-outline'),this.el('span','',this.report(p)));return row;}
  report(p){if(p.state==='unavailable')return this.t('offline');if(!this.valid(p))return this.t('unknown');if(!p.time)return this.t('unknown');const d=new Date(p.time);if(!Number.isFinite(d.getTime()))return this.t('unknown');return `${Date.now()-d.getTime()>15*60000?this.t('stale'):this.t('age')}: ${d.toLocaleString(this._hass.language)}`;}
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
  async refresh(){if(this.refreshing||!this.points?.length)return;this.refreshing=true;this.$('refresh').disabled=true;this.$('refresh-label').textContent=this.t('refreshing');try{const accounts=new Map();for(const p of this.points)accounts.set(this._hass.states[p.id].attributes.findmy_live_account,p.id);await this._hass.callService('homeassistant','update_entity',{entity_id:[...accounts.values()]});this.$('status').textContent=this.t('refreshed');}catch{this.$('status').textContent=this.t('error');}finally{this.refreshing=false;this.$('refresh').disabled=!this.points.length;this.$('refresh-label').textContent=this.t('refresh');}}
  async ring(){const p=this.points.find(p=>p.id===this.selected);if(!p?.ring||!confirm(this.t('confirm')))return;try{await this._hass.callService('button','press',{entity_id:p.ring.entity_id});this.$('status').textContent=this.t('sent');}catch{this.$('status').textContent=this.t('error');}}
}
if(!customElements.get('findmy-live-panel-r8'))customElements.define('findmy-live-panel-r8',FindMyLivePanel);
