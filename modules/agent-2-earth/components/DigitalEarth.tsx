"use client"
import {Cesium as C, React, countries, feature} from '../../agent-4-ui/components/earth-runtime'
import {coords,dayOf,drawing,eventDay,layerNames,parseCommand,replayEnd,replayStart,weatherEffects,type Coordinates,type Geometry,type WeatherScene} from '../commands/protocol'
import WeatherSimulation from './WeatherSimulation'
import {sceneRadius} from '../layers/storm-volume'
import {difference,drawSamples,rainColors,sampleTile,type LayerData} from '../layers/weather'
import {satelliteDetail,shouldShowDetailedImagery} from '../layers/satellite'
import locations from '../../agent-1-chat/fixtures/country-views.json'

const {useEffect,useRef,useState}=React
type Viewer=InstanceType<typeof C.Viewer>
type Layer=InstanceType<typeof C.ImageryLayer>
type Mode='raw'|'corrected'|'difference'|'swipe'
type Draw='point'|'route'|'polygon'
type Api={setWeatherData:(input:{layers:Record<string,LayerData>})=>void;setLayer:(key:string,settings:{visible?:boolean;opacity?:number})=>void;dispatch:(command:unknown)=>Promise<object>;getState:()=>object}
type Row={lat:number;lon:number;issued_at:string;valid_at:string;raw:number;corrected:number;observed:number;regime:string;upper:number}
type Place={id:number;name:string;latitude:number;longitude:number;region:string;country:string}
const world:[number,number,number]=[14,18,19000000]
const bundled:Record<string,[number,number,number]>={...Object.fromEntries(Object.entries(locations).map(([name,v])=>[name,[v[0],v[1],v[2]] as [number,number,number]])),World:world,India:[22.75,78.9,3700000],Gujarat:[22.75,71.5,980000],Ahmedabad:[23.0225,72.5714,420000],Surat:[21.17,72.83,420000],Rajkot:[22.3,70.8,420000]}
const satelliteCredit='NASA Blue Marble · shaded relief and ocean bathymetry'
const labels:Record<Mode,string>={raw:'Raw',corrected:'Corrected',difference:'Difference',swipe:'Swipe'}
const utc=()=>new Date().toISOString().slice(0,10)
const inReplay=(day:string)=>day>=replayStart&&day<=replayEnd
const makeCommand=(action:string,payload:object)=>({version:'1.0',type:'globe.command',request_id:crypto.randomUUID(),action,payload})
const toPosition=([x,y]:Coordinates)=>C.Cartesian3.fromDegrees(x,y)
function series(rows:Row[],key:'raw'|'corrected'|'observed'|'regime'|'upper'):LayerData {
 return {
  source:key==='observed'?'NOAA PERSIANN-CDR':key==='raw'?'NOAA GFS':key==='regime'?'GFS forecast coverage':'GFS + experimental RF',
  timestamp:rows[0].valid_at,issuedAt:rows[0].issued_at,lead:24,units:key==='regime'?'class':'mm / 24 h',
  features:{type:'FeatureCollection',features:rows.map(r=>({geometry:{type:'Point',coordinates:[r.lon,r.lat]},properties:{value:r[key]}}))},
 }
}
export default function DigitalEarth(){
 const mount=useRef<HTMLDivElement>(null)
 const viewer=useRef<Viewer|null>(null)
 const api=useRef<Api|null>(null)
 const drawMode=useRef<Draw>('point'), vertices=useRef<Coordinates[]>([])
 const selected=useRef<Geometry|null>(null)
 const pins=useRef<InstanceType<typeof C.Entity>[]>([])
 const sketch=useRef<InstanceType<typeof C.Entity>[]>([])
 const raster=useRef<Layer[]>([])
 const detailLayer=useRef<Layer|null>(null)
 const detailEnabled=useRef(true)
 const [ready,setReady]=useState(false),[failed,setFailed]=useState(false)
 const [simulation,setSimulation]=useState<WeatherScene|null>(null)
 const [day,setDay]=useState(utc),[mode,setMode]=useState<Mode>('raw'),[playing,play]=useState(false),[speed,setSpeed]=useState(1)
 const [query,setQuery]=useState(''),[focus,setFocus]=useState('World'),[status,setStatus]=useState('')
 const [selectedPoint,setSelectedPoint]=useState<Coordinates|null>(null)
 const [places,setPlaces]=useState<Place[]>([]),[basemap,setBasemap]=useState('')
 const [detail,setDetail]=useState(true),[detailVisible,setDetailVisible]=useState(false)
 const searchRequest=useRef<AbortController|null>(null)
 const [light,setLight]=useState(false),[split,setSplit]=useState(50),[opacity,setOpacity]=useState(.85),[density,setDensity]=useState(50)
 const [draw,setDraw]=useState<Draw>('point'),[count,setCount]=useState(0),[geometry,setGeometry]=useState<Geometry|null>(null)
 const [hosted,setHosted]=useState(false),[layers,setLayers]=useState<Record<string,LayerData>>({}),[visible,setVisible]=useState<Record<string,boolean>>({rainfall:true})
 const [localOpacity,setLocalOpacity]=useState<Record<string,number>>({})
 const [replay,setReplay]=useState<Row[]>([]),[loading,setLoading]=useState(false),[replayError,setReplayError]=useState('')
 const [hour,setHour]=useState(0),[guiding,setGuiding]=useState(false)
 const timers=useRef<ReturnType<typeof setTimeout>[]>([])
 const countrySource=useRef<InstanceType<typeof C.GeoJsonDataSource>|null>(null)

 function emit(value:Geometry,label:string,representative?:Coordinates){
  selected.current=value;setGeometry(value)
  const point=value.type==='Point'?value.coordinates:representative
  if(point)setSelectedPoint(point)
  const detail={version:'1.0',type:'globe.selection',label,geometry:value,properties:{kind:value.type==='Point'?'point':value.type==='LineString'?'route':'region',...(point?{representative:point}:{})}}
  document.dispatchEvent(new CustomEvent('varuna:selection',{detail}))
  if(window.parent!==window)window.parent.postMessage(detail,window.location.origin)
 }
 function camera(label:string,lat:number,lon:number,height:number){
  const v=viewer.current;if(!v)return
  coords(lon,lat)
  setFocus(label)
  v.camera.flyTo({destination:C.Cartesian3.fromDegrees(lon,lat,height),duration:window.matchMedia('(prefers-reduced-motion: reduce)').matches?0:1.15})
 }
 function go(name:string){
  const match=Object.keys(bundled).find(k=>k.toLowerCase()===name.trim().toLowerCase())
  if(!match){setStatus('Choose a country, Gujarat, Ahmedabad, Surat or Rajkot.');return}
  const [lat,lon,height]=bundled[match]
  camera(match,lat,lon,height);setStatus('')
 }
 function clearSketch(){
  const v=viewer.current
  if(v)for(const e of sketch.current)v.entities.remove(e)
  sketch.current=[];vertices.current=[];setCount(0)
 }
 function begin(value:Draw){clearSketch();drawMode.current=value;setDraw(value)}
 function finish(){
  try{const g=drawing(vertices.current,drawMode.current);emit(g,drawMode.current==='route'?'Selected route':'Selected polygon');begin('point')}
  catch(error){setStatus(error instanceof Error?error.message:'Invalid drawing')}
 }
 function addPins(markers:{longitude:number;latitude:number;label?:string;name?:string}[]){
  const v=viewer.current;if(!v)return
  for(const m of markers){
   const [x,y]=coords(m.longitude,m.latitude)
   const label=String(m.label||m.name||'Asset').slice(0,75)
   pins.current.push(v.entities.add({position:C.Cartesian3.fromDegrees(x,y,100),point:{pixelSize:12,color:C.Color.fromCssColorString('#ffc074'),outlineWidth:2,outlineColor:C.Color.BLACK},label:{text:label,font:'12px sans-serif',pixelOffset:new C.Cartesian2(0,-16),showBackground:true,distanceDisplayCondition:new C.DistanceDisplayCondition(0,2200000)},name:label}))
  }
  v.scene.requestRender()
 }
 function clearPins(){
  for(const pin of pins.current)viewer.current?.entities.remove(pin)
  pins.current=[];viewer.current?.scene.requestRender()
 }
 async function riskLayer(hypothetical:boolean){
  const id=hypothetical?'scenario':'asset_exposure'
  try{
   const response=await fetch('/api/v1/risk/'+(hypothetical?'scenario':'exposure'),{
    method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(hypothetical?{rainfall_change_pct:30}:{model:'corrected'}),
   })
   if(!response.ok)throw Error()
   const d=await response.json()
   if(d.status!=='ok')throw Error()
   const points=d.data.geojson.features.map((f:{geometry:LayerData['features']['features'][number]['geometry'];properties:{forecast_probability:number;asset_name:string}})=>({...f,properties:{value:Math.round(f.properties.forecast_probability*100),name:f.properties.asset_name}}))
   const layer:LayerData={source:hypothetical?'Agent 5 · synthetic +30% scenario':'Agent 5 · synthetic portfolio forecast',timestamp:d.issued_at,units:'% simulated probability',features:{type:'FeatureCollection',features:points}}
   setLayers(old=>({...old,[id]:layer}))
   setVisible(old=>({...old,[id]:true,[hypothetical?'asset_exposure':'scenario']:false}))
   clearPins()
   addPins(points.map((p:{geometry:{coordinates:Coordinates};properties:{name:string}})=>({longitude:p.geometry.coordinates[0],latitude:p.geometry.coordinates[1],label:p.properties.name})))
   setStatus(layer.source)
  }catch{setStatus('Risk service unavailable. Replay remains available.')}
 }
 async function highlight(name:string){
  if(name==='Gujarat'){go(name);setStatus('Gujarat camera preset. District boundaries are unavailable.');return}
  const v=viewer.current
  if(!v)return
  const collection=feature(countries as never,countries.objects.countries as never) as unknown as {features:{properties:{name:string};geometry:Geometry}[]}
  const country=collection.features.find(f=>f.properties.name.toLowerCase()===name.toLowerCase())
  if(!country)throw Error('Country boundary unavailable')
  const outline=await C.GeoJsonDataSource.load({type:'Feature',...country},{stroke:C.Color.fromCssColorString('#79e5d4'),strokeWidth:2,fill:C.Color.fromCssColorString('#79e5d4').withAlpha(.13)})
  if(v.isDestroyed())return
  if(countrySource.current)v.dataSources.remove(countrySource.current,true)
  countrySource.current=outline;await v.dataSources.add(outline)
  const [lat,lon]=bundled[country.properties.name]
  emit(country.geometry,country.properties.name,[lon,lat]);go(name)
 }
 function selectPlace(place:Place){
  const point=coords(place.longitude,place.latitude)
  setPlaces([]);setStatus('');setDay(utc());setMode('raw');play(false)
  camera(place.name,place.latitude,place.longitude,45000)
  emit(drawing([point],'point'),[place.name,place.region,place.country].filter(Boolean).join(', '))
 }
 async function searchLocation(name:string){
  searchRequest.current?.abort()
  setPlaces([])
  const local=Object.keys(bundled).find(k=>k.toLowerCase()===name.trim().toLowerCase())
  if(local){
   if(local!=='Gujarat'){setDay(utc());setMode('raw');play(false)}
   if(local==='World'){go(local);setSelectedPoint(null);return}
   if(countries.objects.countries.geometries.some(f=>f.properties.name===local)){await highlight(local);return}
   go(local);const [lat,lon]=bundled[local];emit(drawing([[lon,lat]],'point'),local);return
  }
  if(name.trim().length<2){setStatus('Enter a country or city.');return}
  const controller=new AbortController()
  searchRequest.current=controller
  setStatus('Searching worldwide…')
  try{
   const response=await fetch('/earth-search?q='+encodeURIComponent(name.trim()),{signal:controller.signal})
   const result=await response.json()
   if(controller.signal.aborted)return
   if(!response.ok){setStatus(result.error||'City search unavailable');return}
   setPlaces(result.places)
   setStatus(result.places.length?'Choose a matching place.':'No matching city. Try another spelling.')
  }catch{if(!controller.signal.aborted)setStatus('Online city search unavailable. Country search still works offline.')}
 }

 useEffect(()=>{
  const node=mount.current;if(!node)return
  let disposed=false
  let v:Viewer
  let handler:InstanceType<typeof C.ScreenSpaceEventHandler>|undefined
  const host=window as Window & {CESIUM_BASE_URL?:string;VARUNA_EARTH?:Api;VARUNA_METRICS?:object}
  const start=performance.now()
  host.CESIUM_BASE_URL='/cesium/'
  setHosted(window.parent!==window)
  try{
   v=new C.Viewer(node,{baseLayer:false,animation:false,timeline:false,baseLayerPicker:false,fullscreenButton:false,geocoder:false,homeButton:false,sceneModePicker:false,navigationHelpButton:false,selectionIndicator:false,infoBox:false,scene3DOnly:false,requestRenderMode:true,maximumRenderTimeChange:Infinity})
  }catch{
   setFailed(true)
   if(window.parent!==window)window.parent.postMessage({type:'globe.error'},window.location.origin)
   return
  }
  viewer.current=v
  const cameraControls=v.scene.screenSpaceCameraController
  cameraControls.enableZoom=true
  cameraControls.zoomEventTypes=[C.CameraEventType.WHEEL,C.CameraEventType.PINCH,C.CameraEventType.RIGHT_DRAG]
  cameraControls.minimumZoomDistance=30
  v.scene.canvas.setAttribute('aria-label','Globe. Scroll to zoom, drag to orbit.')
  v.resolutionScale=Math.min(1, (navigator.hardwareConcurrency||4)<=4?.8:1)
  v.scene.backgroundColor=C.Color.fromCssColorString('#030912')
  v.scene.globe.baseColor=C.Color.fromCssColorString('#123449')
  v.scene.globe.enableLighting=false
  if(v.scene.skyBox)v.scene.skyBox.show=false
  v.scene.globe.showGroundAtmosphere=true
  v.camera.setView({destination:C.Cartesian3.fromDegrees(world[1],world[0],world[2])})
  const tileProvider=new C.UrlTemplateImageryProvider({
   url:satelliteDetail.url,
   tilingScheme:new C.WebMercatorTilingScheme(),
   maximumLevel:satelliteDetail.maximumLevel,
   credit:new C.Credit(satelliteDetail.credit,true),
  })
  const satellite=v.imageryLayers.addImageryProvider(tileProvider)
  satellite.show=false
  // Keep the satellite mosaic between the world basemap and the weather layers.
  detailLayer.current=satellite
  function updateDetail(){
   if(v.isDestroyed())return
   const show=shouldShowDetailedImagery(detailEnabled.current,v.camera.positionCartographic.height)
   if(show===satellite.show)return
   satellite.show=show
   setDetailVisible(show)
   v.scene.requestRender()
  }
  const unsubscribeCamera=v.camera.moveEnd.addEventListener(updateDetail)
  const unsubscribeError=tileProvider.errorEvent.addEventListener((error)=>{
   error.retry=false
  })
  handler=new C.ScreenSpaceEventHandler(v.scene.canvas)
  handler.setInputAction(({position}:{position:InstanceType<typeof C.Cartesian2>})=>{
   const ray=v.camera.getPickRay(position)
   const p=ray&&v.scene.globe.pick(ray,v.scene)
   if(!p)return
   const g=C.Cartographic.fromCartesian(p),xy:Coordinates=[C.Math.toDegrees(g.longitude),C.Math.toDegrees(g.latitude)]
   if(drawMode.current==='point'){
    const label=`${xy[1].toFixed(3)}°, ${xy[0].toFixed(3)}°`
    setFocus(label);emit(drawing([xy],'point'),label);return
   }
   if(vertices.current.length>=100)return
   vertices.current.push(xy);setCount(vertices.current.length)
   sketch.current.push(v.entities.add({position:toPosition(xy),point:{pixelSize:8,color:C.Color.CYAN}}))
   const n=vertices.current.length
   if(n>1)sketch.current.push(v.entities.add({polyline:{positions:vertices.current.slice(-2).map(toPosition),width:3,material:C.Color.CYAN,clampToGround:true}}))
   v.scene.requestRender()
  },C.ScreenSpaceEventType.LEFT_CLICK)
  const instance:Api={
   setWeatherData:({layers:incoming})=>setLayers(old=>({...old,...incoming})),
   setLayer:(key,settings)=>{setVisible(old=>({...old,[key]:settings.visible??true}));if(settings.opacity!==undefined)setLocalOpacity(old=>({...old,[key]:settings.opacity!}))},
   getState:()=>({camera:{latitude:C.Math.toDegrees(v.camera.positionCartographic.latitude),longitude:C.Math.toDegrees(v.camera.positionCartographic.longitude),altitude_m:v.camera.positionCartographic.height},selection:selected.current,renderer:'cesium'}),
   dispatch:async (input)=>{
    let request_id:string|undefined
    try{
     const c=parseCommand(input);request_id=c.request_id;const p=c.payload
     switch(c.action){
      case 'fly_to': setSelectedPoint(coords(p.longitude,p.latitude));camera('Selected location',Number(p.latitude),Number(p.longitude),Number(p.altitude_m??(typeof p.zoom==='number'?Math.max(100000,p.zoom*6500000):750000)));break
      case 'set_layer': instance.setLayer(String(p.layer),p as {visible?:boolean;opacity?:number});break
      case 'set_time': setDay(dayOf(p.day??p.timestamp));break
      case 'play_timeline': play(true);break
      case 'pause_timeline': play(false);break
      case 'reset_view': go('World');setSelectedPoint(null);setSimulation(null);break
      case 'show_weather_simulation': {
       const scenario=p as WeatherScene
       play(false)
       setSimulation(scenario)
       setFocus(scenario.name)
       if(v.scene.mode!==C.SceneMode.SCENE3D)v.scene.morphTo3D(0)
       const radius=sceneRadius(scenario.effects)
       const target=C.Cartesian3.fromDegrees(scenario.longitude,scenario.latitude,0)
       v.camera.flyToBoundingSphere(new C.BoundingSphere(target,radius),{
        offset:new C.HeadingPitchRange(C.Math.toRadians(20),C.Math.toRadians(-52),radius*3.25),
        duration:window.matchMedia('(prefers-reduced-motion: reduce)').matches?0:1.5,
       })
       break
      }
      case 'clear_weather_simulation': setSimulation(null);break
      case 'highlight_region': await highlight(String(p.region??(Array.isArray(p.country_codes)&&p.country_codes[0]==='IND'?'India':'')));break
      case 'clear_markers': clearPins();break
      case 'add_markers': addPins(p.markers as Parameters<typeof addPins>[0]);break
      case 'compare_views': setDay(current=>inReplay(current)?current:eventDay);setMode(p.mode==='difference'?'difference':'swipe');break
     }
     return {type:'globe.response',request_id,ok:true}
    }catch(error){return {type:'globe.response',request_id,ok:false,error:error instanceof Error?error.message:'Invalid command'}}
   },
  }
  host.VARUNA_EARTH=instance;api.current=instance
  const parentOrigin=new URLSearchParams(window.location.search).get('trusted_origin')
  function messages(e:MessageEvent){
   if(parentOrigin!==window.location.origin||e.origin!==parentOrigin||e.source!==window.parent||window===window.parent)return
   if(e.data?.type==='globe.ping'){window.parent.postMessage({type:'globe.pong'},window.location.origin);return}
   void instance.dispatch(e.data).then(result=>window.parent.postMessage(result,window.location.origin))
  }
  window.addEventListener('message',messages)
  setReady(true)
  if(parentOrigin===window.location.origin&&window.parent!==window)window.parent.postMessage({type:'globe.ready',renderer:'cesium'},parentOrigin)
  void (async()=>{
   try{
    const provider=await C.SingleTileImageryProvider.fromUrl('/earth-assets/blue-marble.jpg',{
     rectangle:C.Rectangle.MAX_VALUE,credit:new C.Credit(satelliteCredit,true),
    })
    return {provider,label:satelliteCredit}
   }catch{
    const provider=await C.TileMapServiceImageryProvider.fromUrl('/cesium/Assets/Textures/NaturalEarthII/')
    return {provider,label:'Natural Earth · shaded relief'}
   }
  })().then(({provider,label})=>{
   if(disposed)return
   const imagery=v.imageryLayers.addImageryProvider(provider,0)
   imagery.gamma=1.03
   setBasemap(label)
   v.scene.requestRender()
   host.VARUNA_METRICS={basemapProviderReadyMs:Math.round(performance.now()-start),resolutionScale:v.resolutionScale}
  }).catch(()=>{if(!disposed)setStatus('Local basemap unavailable')})
  return ()=>{
   disposed=true;searchRequest.current?.abort();window.removeEventListener('message',messages)
   unsubscribeCamera();unsubscribeError();detailLayer.current=null
   for(const timer of timers.current)clearTimeout(timer)
   handler?.destroy()
   if(host.VARUNA_EARTH===instance)delete host.VARUNA_EARTH
   viewer.current=null;api.current=null;raster.current=[]
   if(!v.isDestroyed())v.destroy()
  }
 },[])

 useEffect(()=>{
  detailEnabled.current=detail
  const v=viewer.current,layer=detailLayer.current
  if(!v||!layer)return
  layer.show=shouldShowDetailedImagery(detail,v.camera.positionCartographic.height)
  setDetailVisible(layer.show)
  v.scene.requestRender()
 },[detail,ready])

 useEffect(()=>{
  const v=viewer.current;if(!ready||!v)return
  v.scene.globe.enableLighting=light
  v.clock.currentTime=inReplay(day)?C.JulianDate.fromIso8601(day+'T12:00:00Z'):C.JulianDate.now();v.scene.requestRender()
 },[day,light,ready])
 useEffect(()=>{
  if(!playing)return
  const timer=setInterval(()=>setDay(before=>{
   if(!inReplay(before)||before>=replayEnd)return replayStart
   return new Date(Date.parse(before)+86400000).toISOString().slice(0,10)
  }),1500/speed)
  return ()=>clearInterval(timer)
 },[playing,speed])
 useEffect(()=>{
  if(!inReplay(day)){setReplay([]);setReplayError('');setLoading(false);return}
  const ctrl=new AbortController();setLoading(true);setReplay([]);setReplayError('')
  void fetch('/earth-replay/'+day,{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(rows=>{
   if(!Array.isArray(rows)||!rows.length)throw Error()
   if(!ctrl.signal.aborted)setReplay(rows)
  }).catch(()=>{if(!ctrl.signal.aborted)setReplayError('Replay data unavailable')}).finally(()=>{if(!ctrl.signal.aborted)setLoading(false)})
  return ()=>ctrl.abort()
 },[day])

 useEffect(()=>{
  if(!ready||inReplay(day))return
  const keyMap:Record<string,string>={rainfall:'rain',wind:'wind',temperature:'temp',clouds:'clouds',pressure:'pressure',humidity:'humidity',rainfall_probability:'pop'}
  const ctrl=new AbortController()
  const hostManaged=['rainfall','temperature','wind','clouds']
  const active=Object.entries(visible).filter(([key,on])=>on&&keyMap[key]&&(!hosted||!hostManaged.includes(key)))
  const jobs=active.map(async ([key])=>{
   if(!selectedPoint)throw Error('Select a weather point')
   const [lon,lat]=selectedPoint
   const r=await fetch(`/api/v1/weather/layers?key=${keyMap[key]}&lat=${lat}&lon=${lon}&hour_index=${hour}`,{signal:ctrl.signal})
   if(!r.ok)throw Error()
   const d=await r.json()
   if(d.status!=='ok')throw Error()
   return [key,{source:d.source.join(' / '),timestamp:d.valid_at,units:d.data.units,features:d.data,issuedAt:d.issued_at,lead:d.data.features[0]?.properties.lead_h}] as const
  })
  void Promise.allSettled(jobs).then(results=>{
   if(ctrl.signal.aborted)return
   setLayers(old=>{
    const next={...old}
    active.forEach(([key])=>delete next[key])
    for(const result of results)if(result.status==='fulfilled')next[result.value[0]]=result.value[1]
    return next
   })
  })
  return ()=>ctrl.abort()
 },[day,hour,selectedPoint,hosted,ready,visible])

 useEffect(()=>{
  const v=viewer.current
  if(!ready||!v||v.isDestroyed()||simulation)return
  const overlays:ReturnType<typeof drawSamples>[]=[]
  let aborted=false
  const display=inReplay(day)?Object.fromEntries(Object.entries(layers).filter(([key])=>key==='asset_exposure'||key==='scenario')):{...layers}
  if(inReplay(day)){
   delete display.rainfall;delete display.corrected_rainfall
   if(replay.length){
    display.rainfall=series(replay,'raw')
    display.corrected_rainfall=series(replay,'corrected')
    display.observed=series(replay,'observed')
    display.monsoon_regime=series(replay,'regime')
    display.forecast_uncertainty=series(replay,'upper')
   }
  }
  if(mode==='swipe'&&replay.length){
   void Promise.all([sampleTile('rainfall',display.rainfall),sampleTile('corrected_rainfall',display.corrected_rainfall)]).then(tiles=>{
    if(aborted||v.isDestroyed())return
    for(const [index,tile] of tiles.entries()){
     const layer=v.imageryLayers.addImageryProvider(tile)
     layer.alpha=opacity
     layer.splitDirection=index===0?C.SplitDirection.LEFT:C.SplitDirection.RIGHT
     raster.current.push(layer)
    }
    v.scene.requestRender()
   }).catch(()=>{if(!aborted)setReplayError('Swipe imagery unavailable')})
  }else if(replay.length&&(visible.rainfall||visible.corrected_rainfall)){
   if(mode==='difference')overlays.push(drawSamples(v,'difference',difference(display.rainfall,display.corrected_rainfall),opacity,density))
   else {
    const id=mode==='corrected'||!visible.rainfall?'corrected_rainfall':'rainfall'
    overlays.push(drawSamples(v,id,display[id],opacity,density))
   }
  }
  Object.entries(display).forEach(([key,data])=>{
   if(!visible[key]||(replay.length&&['rainfall','corrected_rainfall'].includes(key)))return
   overlays.push(drawSamples(v,key,data,localOpacity[key]??opacity,density))
  })
  v.scene.requestRenderMode=!visible.wind
  v.scene.requestRender()
  return ()=>{
   aborted=true
   if(!v.isDestroyed()){
    for(const overlay of overlays)v.dataSources.remove(overlay,true)
    for(const layer of raster.current)v.imageryLayers.remove(layer,true)
   }
   raster.current=[]
  }
 },[ready,day,layers,visible,localOpacity,opacity,density,replay,mode,simulation])
 useEffect(()=>{const v=viewer.current;if(ready&&v){v.scene.splitPosition=split/100;v.scene.requestRender()}},[split,ready])

 function guide(){
  if(guiding){for(const t of timers.current)clearTimeout(t);timers.current=[];setGuiding(false);return}
  setGuiding(true);go('India');setDay(eventDay);setMode('raw')
  timers.current=[setTimeout(()=>go('Gujarat'),1500),setTimeout(()=>setMode('swipe'),3300),setTimeout(()=>void riskLayer(false),5500),setTimeout(()=>{void riskLayer(true);setGuiding(false)},8700)]
 }
 function switchMode(value:Mode){
  if(!inReplay(day)){setDay(eventDay);go('Gujarat')}
  setVisible(old=>({...old,rainfall:true}));setMode(value)
 }
 const sample=inReplay(day)?replay.length?series(replay,mode==='raw'?'raw':'corrected'):null:Object.keys(layers).map(k=>visible[k]?layers[k]:undefined).find(Boolean)
 return <main className={`de ${hosted?'de-hosted':''}`}>
  <div className="de-canvas" ref={mount} aria-label="Interactive Cesium Earth"/>
  {failed?<section className="de-fallback"><h1>Earth viewer unavailable</h1><p>This browser could not start WebGL. Open the flat map or view the rainfall records directly.</p><a href="/earth-fallback">Flat world map</a> <a href={'/earth-replay/'+eventDay}>Rainfall records</a></section>:<>
  <header className="de-header">
   {!hosted&&<div><p className="de-eyebrow">VARUNA / EARTH OBSERVATORY</p><h1>{focus==='World'?'Planet Earth':focus}</h1><p className="de-credit">{detailVisible?'Sentinel-2 satellite detail · 2024':basemap||'Loading basemap…'}</p></div>}
   <form onSubmit={e=>{e.preventDefault();void searchLocation(query).catch(()=>setStatus('Location unavailable'))}}>
    <input aria-label="Find a country or city" placeholder="Search country or city" value={query} onChange={e=>setQuery(e.target.value)} list="de-places"/>
    <datalist id="de-places">{Object.keys(bundled).sort().map(n=><option key={n} value={n}/>)}</datalist><button>Go</button>
   </form>
   {places.length>0&&<ul className="de-search-results" aria-label="Matching places">{places.map(p=><li key={p.id}><button onClick={()=>selectPlace(p)}><strong>{p.name}</strong><small>{[p.region,p.country].filter(Boolean).join(', ')}</small></button></li>)}</ul>}
   <div className="de-actions"><button type="button" onClick={()=>void searchLocation('World')}>World</button><button type="button" onClick={()=>void searchLocation('India')}>India</button><button type="button" onClick={()=>void searchLocation('Gujarat')}>Gujarat</button><button type="button" onClick={guide}>{guiding?'Stop demo':'Gujarat replay'}</button></div>
  </header>
  <aside className="de-tools" aria-label="Earth controls">
   <details><summary>Simulate</summary><div className="de-sheet">
    <small>Choose an effect for the selected point. With no point selected, use the Florida demo.</small>
    <div className="de-actions">{weatherEffects.map(effect=><button key={effect} onClick={()=>{
     const [longitude,latitude]=selectedPoint??[-81.7,27.8]
     void api.current?.dispatch(makeCommand('show_weather_simulation',{longitude,latitude,name:selectedPoint?(focus==='World'?'Selected point':focus):'Florida demo',effects:[effect]}))
    }}>{effect}</button>)}</div>
   </div></details>
   <details><summary>Layers</summary><div className="de-sheet">
    {Object.entries(layerNames).map(([id,label])=>{
     const local=inReplay(day)&&['rainfall','corrected_rainfall','observed','monsoon_regime','forecast_uncertainty'].includes(id)
     const data=layers[id]
     return <label key={id}><input type="checkbox" checked={!!visible[id]} onChange={e=>setVisible(old=>({...old,[id]:e.target.checked}))}/><span>{label}<small>{data?`${data.source} · ${data.units} · ${data.timestamp.slice(0,16)}Z`:local?'Gujarat replay':'No loaded data'}</small></span></label>
    })}
    <label>Opacity <input type="range" aria-label="Layer opacity" min={.1} max={1} step={.05} value={opacity} onChange={e=>setOpacity(+e.target.value)}/></label>
    <label>Wind sample density <input type="range" aria-label="Wind sample density" min={10} max={100} step={10} value={density} onChange={e=>setDensity(+e.target.value)}/></label>
    <div className="de-actions"><button onClick={()=>void riskLayer(false)}>Demo assets</button><button onClick={()=>void riskLayer(true)}>Demo +30%</button></div>
   </div></details>
   <details><summary>Draw</summary><div className="de-sheet"><div className="de-actions">{(['point','route','polygon'] as const).map(k=><button key={k} aria-pressed={draw===k} onClick={()=>begin(k)}>{k}</button>)}</div>
    <small>{draw==='point'?'Click the globe to select a point.':`${count} vertices · click to add`}</small>
    {draw!=='point'&&<button onClick={finish}>Finish geometry</button>}
    {geometry&&<a download="varuna-selection.geojson" href={'data:application/geo+json;charset=utf-8,'+encodeURIComponent(JSON.stringify({type:'Feature',geometry,properties:{label:focus}}))}>Export GeoJSON</a>}
   </div></details>
   <details><summary>View</summary><div className="de-sheet"><div className="de-actions">
    <small>Scroll over the globe to zoom. Drag to orbit.</small>
    <button onClick={()=>viewer.current?.camera.zoomIn(viewer.current.camera.positionCartographic.height*.25)} aria-label="Zoom in">+</button>
    <button onClick={()=>viewer.current?.camera.zoomOut(viewer.current.camera.positionCartographic.height*.25)} aria-label="Zoom out">−</button>
    <button onClick={()=>{const v=viewer.current;if(v)v.scene.mode===C.SceneMode.SCENE3D?v.scene.morphTo2D(.65):v.scene.morphTo3D(.65)}}>2D / 3D</button>
    <button onClick={()=>setLight(!light)} aria-pressed={light}>Sun lighting</button>
    <button onClick={()=>setDetail(!detail)} aria-pressed={detail}>Satellite detail</button>
   </div></div></details>
  </aside>
  {simulation&&viewer.current&&<WeatherSimulation key={`${simulation.name}:${simulation.effects.join(',')}`} viewer={viewer.current} scene={simulation} onClose={()=>setSimulation(null)}/>}
  {!simulation&&mode==='swipe'&&inReplay(day)&&replay.length>0&&<div className="de-divider" style={{left:split+'%'}} aria-hidden/>}
  <section className="de-console" aria-label="Forecast and timeline">
    <div className="de-toolbar"><div className="de-segments" aria-label="Forecast view">{(Object.keys(labels) as Mode[]).map(k=><button key={k} aria-pressed={mode===k} onClick={()=>switchMode(k)}>{labels[k]}</button>)}</div>
     <button type="button" onClick={()=>{play(false);setDay(utc());setMode('raw')}}>Today</button></div>
    {mode==='swipe'&&inReplay(day)&&<label className="de-swiper">Raw <input aria-label="Forecast swipe" type="range" min={5} max={95} value={split} onChange={e=>setSplit(+e.target.value)}/> Corrected</label>}
    <div className="de-timing"><button onClick={()=>{if(!inReplay(day))setDay(eventDay);play(!playing)}}>{playing?'Pause':'Play replay'}</button>
     <input type="date" aria-label="Weather date" value={day} onChange={e=>{try{setDay(dayOf(e.target.value))}catch{}}}/>
     <select aria-label="Playback speed" value={speed} onChange={e=>setSpeed(+e.target.value)}>{[.5,1,2,4].map(x=><option key={x} value={x}>{x}×</option>)}</select>
    </div>
    {inReplay(day)?<input type="range" aria-label="August 2024 replay day" min={15} max={31} value={+day.slice(-2)} onChange={e=>setDay('2024-08-'+e.target.value)}/>:!hosted&&<label className="de-swiper">Forecast step <input type="range" min={0} max={15} value={hour} onChange={e=>setHour(+e.target.value)}/><span>{hour+1}</span></label>}
    {!simulation&&sample&&<div className="de-meta">
     <strong>{mode==='difference'?'Corrected − raw':mode==='swipe'?'Raw / corrected':sample.units}</strong>
     <span>{sample.source} · valid {sample.timestamp.slice(0,16).replace('T',' ')} UTC</span>
     {sample.issuedAt&&<span>Initialized {sample.issuedAt.slice(0,16).replace('T',' ')} UTC · +{sample.lead} h</span>}
     {inReplay(day)&&<div className="de-ramp">{mode==='difference'?<><span style={{color:'#62b4ed'}}>Negative (mm)</span><span style={{color:'#ff9164'}}>Positive (mm)</span></>:rainColors.map((c,i)=><span style={{borderColor:c}} key={c}>{[0,2.5,16,32,'64.5+'][i]}</span>)}</div>}
    </div>}
    <output>{simulation?'Weather overlays paused during the simulation':status||replayError||(loading?'Loading archive…':inReplay(day)?'Gujarat archive · experimental correction':sample?'Forecast · selected point':'Select a place or click the globe for weather')}</output>
  </section>
  </>}
 </main>
}

