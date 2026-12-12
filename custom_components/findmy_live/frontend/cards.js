// FindMy Live dashboard cards. Reuse our own map panel; no additional libraries.
import './panel-r8.js?v=0.3.0.dev20';

const Panel=customElements.get('findmy-live-panel-r8');
const texts={
  map:['FindMy Live – Map','FindMy Live – Standortkarte'],
  devices:['FindMy Live – Devices','FindMy Live – Geräteübersicht'],
  device:['FindMy Live – Device','FindMy Live – Einzelgerät'],
  title:['Title','Titel'], choose:['Devices','Geräte'], all:['All FindMy Live devices','Alle FindMy Live-Geräte'],
  height:['Map height (px)','Kartenhöhe (px)'], details:['Show device details','Gerätedetails anzeigen'],
  empty:['No FindMy Live devices available yet.','Noch keine FindMy Live-Geräte verfügbar.'],
  auto:['First available device','Erstes verfügbares Gerät']
};
const tr=(hass,k)=>texts[k][hass?.language?.startsWith('de')?1:0];
function trackers(hass){
  return Object.values(hass?.states||{}).filter(s=>s.entity_id.startsWith('device_tracker.')&&s.attributes?.findmy_live_id).sort((a,b)=>a.entity_id.localeCompare(b.entity_id));
}
function selectedTrackers(hass,config,mode){
  const all=trackers(hass);
  if(mode==='device')return config.entity?all.filter(s=>s.entity_id===config.entity):all.slice(0,1);
  return config.entities?.length?all.filter(s=>config.entities.includes(s.entity_id)):all;
}
function make(tag,text){
  const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;
}
class FindMyCard extends Panel{
  constructor(){super();this.cardMode='map';this.config={};}
  static getConfigElement(){const e=document.createElement('findmy-live-card-editor');e.mode=this.mode;return e;}
  static getStubConfig(hass){return this.mode==='device'?{entity:trackers(hass)[0]?.entity_id||''}:this.mode==='map'?{height:360,show_details:true}:{};}
  setConfig(config){
    if(!config||typeof config!=='object')throw new Error('Ungültige Kartenkonfiguration');
    if(config.entities!==undefined&&(!Array.isArray(config.entities)||config.entities.some(x=>typeof x!=='string')))throw new Error('Ungültige Entitäten');
    this.config={...config};this.signature='';
    this.style.setProperty('--findmy-map-height',Math.max(200,Math.min(800,Number(config.height)||360))+'px');
    if(this.built)this.update(true);
  }
  build(){
    super.build();
    const card=make('ha-card'),body=make('div');body.className='embedded';
    const title=make('h2');title.id='cardtitle';title.className='cardtitle';
    const main=this.shadowRoot.querySelector('main');
    card.append(title,body);body.append(main);this.shadowRoot.append(card);
    const style=make('style',`
      :host{display:block;background:transparent;min-height:0}
      header{display:none!important}.cardtitle{font-size:17px;font-weight:600;padding:16px 16px 4px;margin:0}
      .embedded main{display:block;min-height:0;padding:12px;max-width:none}
      .embedded .workspace{gap:9px}.embedded .mapbox{border:0;border-radius:8px}
      .embedded .toolbar{padding:0 0 8px;gap:6px}.embedded .toolbar button{font-size:12px;min-height:36px;padding:7px 9px}
      .embedded .map{height:var(--findmy-map-height,360px);border:1px solid var(--line);border-radius:8px}
      .embedded .detail{padding:10px;min-height:0;gap:10px}.embedded #details{gap:10px}
      .embedded .detailidentity{padding:0;border:0}.embedded .detailstat{border:0;padding:0}
      .embedded .list{padding:0;background:transparent;border:0}.embedded .listhead{display:none}
      .embedded #items{display:flex;flex-direction:column;gap:8px}.embedded .item{padding:10px;border-radius:8px}
      .embedded .item .deviceicon{width:34px}.embedded .item .devicecopy{gap:3px}
      :host([data-card-mode="map"]) .list{display:none}
      :host([data-card-mode="devices"]) .workspace{display:none}
      :host([data-card-mode="device"]) .list,:host([data-card-mode="device"]) .mapbox{display:none}
      :host([data-card-mode="device"]) .detail{border:0;padding:2px;box-shadow:none}
      :host([data-card-mode="device"]) #details{flex-basis:100%}
      :host([data-card-mode="device"]) #ring{width:100%}
      :host([data-hide-details]) .detail{display:none}
      .status{padding:0 2px}
    `);this.shadowRoot.append(style);
    this.setAttribute('data-card-mode',this.cardMode);
  }
  update(force=false){
    if(!this._hass||!this.built)return;
    const original=this._hass;
    const chosen=selectedTrackers(original,this.config,this.cardMode);
    const keep=new Set(chosen.map(s=>s.entity_id));
    if(this.cardMode==='device')this.selected=chosen[0]?.entity_id||null;
    this.$('cardtitle').textContent=this.config.title||tr(original,this.cardMode);
    this.toggleAttribute('data-hide-details',this.cardMode==='map'&&this.config.show_details===false);
    const states=Object.fromEntries(Object.entries(original.states).filter(([id,s])=>!id.startsWith('device_tracker.')||!s.attributes?.findmy_live_id||keep.has(id)));
    this._hass={...original,states};
    try{super.update(force);}finally{this._hass=original;}
    if(!chosen.length){
      if(this.cardMode==='devices')this.$('items').textContent=tr(original,'empty');
      if(this.cardMode==='device')this.$('details').textContent=tr(original,'empty');
    }
  }
  draw(){if(this.cardMode==='map')super.draw();}
  select(id){
    if(this.cardMode==='devices'){
      this.dispatchEvent(new CustomEvent('hass-more-info',{detail:{entityId:id},bubbles:true,composed:true}));return;
    }
    super.select(id);
  }
  getCardSize(){return this.cardMode==='map'?Math.ceil((Number(this.config.height)||360)/50)+2:this.cardMode==='device'?3:Math.max(2,(this.points?.length||1)*2);}
  getGridOptions(){return {columns:this.cardMode==='map'?12:6,min_columns:3,min_rows:this.cardMode==='map'?4:2};}
}
class MapCard extends FindMyCard{static mode='map';constructor(){super();this.cardMode='map';}}
class DevicesCard extends FindMyCard{static mode='devices';constructor(){super();this.cardMode='devices';}}
class DeviceCard extends FindMyCard{static mode='device';constructor(){super();this.cardMode='device';}}
class CardEditor extends HTMLElement{
  constructor(){super();this.attachShadow({mode:'open'});this.mode='map';this.config={};this.sig='';}
  setConfig(config){this.config={...config};this.render();}
  set hass(v){this._hass=v;const sig=JSON.stringify([v.language,trackers(v).map(s=>[s.entity_id,s.attributes.findmy_live_name||s.attributes.friendly_name])]);if(sig!==this.sig){this.sig=sig;this.render();}}
  connectedCallback(){this.render();}
  change(patch){this.config={...this.config,...patch};this.dispatchEvent(new CustomEvent('config-changed',{detail:{config:this.config},bubbles:true,composed:true}));}
  render(){
    if(!this.isConnected)return;
    const root=this.shadowRoot;root.replaceChildren();
    root.append(make('style',`label{display:flex;flex-direction:column;gap:6px;margin:12px 0;color:var(--primary-text-color);font-size:14px}input,select{box-sizing:border-box;font:inherit;color:inherit;background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:6px;padding:10px;width:100%}select[multiple]{min-height:112px}.check{flex-direction:row;align-items:center}.check input{width:auto}small{color:var(--secondary-text-color)}`));
    const label=(key,control)=>{const l=make('label',tr(this._hass,key));l.append(control);root.append(l);};
    const title=make('input');title.value=this.config.title||'';title.onchange=()=>this.change({title:title.value.trim()});label('title',title);
    const select=make('select');select.multiple=this.mode!=='device';
    if(this.mode==='device'){const option=make('option',tr(this._hass,'auto'));option.value='';select.append(option);}
    const configured=this.mode==='device'?[this.config.entity||'']:(this.config.entities||[]);
    const available=trackers(this._hass);
    const known=new Set(available.map(s=>s.entity_id));
    for(const s of available){const option=make('option',s.attributes.findmy_live_name||s.attributes.friendly_name||s.entity_id);option.value=s.entity_id;option.selected=configured.includes(option.value);select.append(option);}
    for(const id of configured.filter(id=>id&&!known.has(id))){const option=make('option',id);option.value=id;option.selected=true;select.append(option);}
    if(this.mode==='device')select.value=this.config.entity||'';
    select.onchange=()=>this.change(this.mode==='device'?{entity:select.value}:{entities:Array.from(select.selectedOptions,o=>o.value)});
    label('choose',select);
    if(this.mode!=='device'){const hint=make('small',tr(this._hass,'all')+' (–)');root.append(hint);}
    if(this.mode==='map'){
      const height=make('input');height.type='number';height.min=200;height.max=800;height.step=20;height.value=this.config.height||360;height.onchange=()=>this.change({height:Math.max(200,Math.min(800,Number(height.value)||360))});label('height',height);
      const l=make('label');l.className='check';const box=make('input');box.type='checkbox';box.checked=this.config.show_details!==false;box.onchange=()=>this.change({show_details:box.checked});l.append(box,make('span',tr(this._hass,'details')));root.append(l);
    }
  }
}
if(!customElements.get('findmy-live-card-editor'))customElements.define('findmy-live-card-editor',CardEditor);
for(const [type,cls,mode] of [['findmy-live-map-card',MapCard,'map'],['findmy-live-devices-card',DevicesCard,'devices'],['findmy-live-device-card',DeviceCard,'device']]){
  if(!customElements.get(type))customElements.define(type,cls);
  window.customCards=window.customCards||[];
  if(!window.customCards.some(card=>card.type===type))window.customCards.push({type,name:texts[mode][1],description:texts[mode][1],preview:true,documentationURL:'https://github.com/mirkohd1999/findmy-live/tree/native-client'});
}
