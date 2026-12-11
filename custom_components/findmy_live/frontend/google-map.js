// Runs in an opaque-origin sandbox; never receives Home Assistant credentials or service access.
(() => {
  let map, started=false, lastView='', points=new Map(), ready=false;
  const tell=(type,payload={})=>parent.postMessage({channel:'findmy-live-map',type,payload},'*');
  window.gm_authFailure=()=>tell('error');
  window.findmyGoogleReady=()=>{
    try {
      map=new google.maps.Map(document.getElementById('map'),{center:{lat:0,lng:0},zoom:2,mapTypeId:'satellite',streetViewControl:false,fullscreenControl:false,mapTypeControl:false,clickableIcons:false});
      map.addListener('dragstart',()=>tell('move'));
      map.addListener('zoom_changed',()=>{if(!ready)return;});
      ready=true;tell('ready');
    }catch{tell('error');}
  };
  window.addEventListener('message', event=>{
    if(event.source!==parent||event.data?.channel!=='findmy-live-map')return;
    const {type,payload:p}=event.data;
    if(type==='init'&&!started){
      if(typeof p?.key!=='string'||!p.key)return;tell('loading');started=true;
      const script=document.createElement('script');
      const url=new URL('https://maps.googleapis.com/maps/api/js');
      for(const [k,v] of Object.entries({key:p.key,v:'quarterly',loading:'async',callback:'findmyGoogleReady',auth_referrer_policy:'origin'}))url.searchParams.set(k,v);
      script.src=url.href;script.async=true;script.referrerPolicy='strict-origin-when-cross-origin';script.onerror=()=>tell('error');document.head.append(script);return;
    }
    if(!map)return;
    if(type==='zoom'){map.setZoom(Math.max(2,Math.min(21,map.getZoom()+Number(p.delta))));return;}
    if(type!=='update'||!Array.isArray(p?.points))return;
    if(['roadmap','satellite','hybrid'].includes(p.type))map.setMapTypeId(p.type);
    const keep=new Set();
    for(const device of p.points){
      if(!Number.isFinite(device.lat)||!Number.isFinite(device.lon))continue;
      keep.add(device.id);const position={lat:device.lat,lng:device.lon};
      let item=points.get(device.id);
      if(!item){
        const marker=new google.maps.Marker({map,position,title:String(device.name)});
        marker.addListener('click',()=>tell('select',{id:device.id}));
        const circle=new google.maps.Circle({map,strokeColor:'#1465d5',strokeOpacity:.7,strokeWeight:1,fillColor:'#1465d5',fillOpacity:.15,center:position,radius:0});
        item={marker,circle};points.set(device.id,item);
      }
      item.marker.setPosition(position);item.marker.setTitle(String(device.name));item.marker.setZIndex(p.selected===device.id?1000:10);
      item.circle.setCenter(position);item.circle.setRadius(Number.isFinite(device.acc)?Math.max(0,device.acc):0);
    }
    for(const [id,item] of points)if(!keep.has(id)){item.marker.setMap(null);item.circle.setMap(null);points.delete(id);}
    const view=JSON.stringify([p.center,p.zoom,p.selected]);
    if(p.follow&&view!==lastView&&Array.isArray(p.center)&&p.center.every(Number.isFinite)){
      map.setCenter({lat:p.center[0],lng:p.center[1]});map.setZoom(p.zoom);lastView=view;
    }
  });
})();