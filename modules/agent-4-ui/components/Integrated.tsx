"use client"
import {useEffect,useRef,useState} from 'react'
import AppShell from './AppShell'
import VarunaChat,{type GlobeState} from '../../agent-1-chat/frontend/Chat'
import type {ChatSlotProps,EarthSlotProps,GlobeCommand,Place,RiskSlotProps,WeatherSlotProps} from '@/contracts/types'
import RiskPanel from './RiskPanel'

const origin=()=>window.location.origin
const dateNow=()=>new Date().toISOString().slice(0,10)
const isReplay=(day:string)=>day>='2024-08-15'&&day<='2024-08-31'
const reload='varuna:date'
const layerChange='varuna:layer'
async function get(path:string,body?:object,signal?:AbortSignal){
 const r=await fetch('/api/v1/'+path,{signal,...(body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})})
 if(!r.ok)throw Error('Service unavailable')
 const result=await r.json()
 if(result.status!=='ok')throw Error('Data unavailable')
 return result
}
function Earth({location,layers,timeISO,forecastMode,command}:EarthSlotProps){
 const frame=useRef<HTMLIFrameElement>(null)
 const [src,setSrc]=useState('')
 const [ready,setReady]=useState(false)
 const [status,setStatus]=useState('Starting Earth…')
 const [chatLayer,setChatLayer]=useState('')
 const send=(action:string,payload:object,request_id=crypto.randomUUID())=>frame.current?.contentWindow?.postMessage({version:'1.0',type:'globe.command',request_id,action,payload},origin())
 useEffect(()=>{
  function listen(e:MessageEvent){
   if(e.origin!==origin()||e.source!==frame.current?.contentWindow)return
   const d=e.data
   if(d?.type==='globe.ready'||d?.type==='globe.pong'){setReady(true);setStatus('')}
   if(d?.type==='globe.error'){
    if(!frame.current?.getAttribute('src')?.startsWith('/earth?')){
     setReady(false);setSrc('/earth?trusted_origin='+encodeURIComponent(origin()))
     setStatus('Switching to the original Earth viewer…')
    }else setStatus('Earth could not initialize. WebGL is required.')
   }
   if(d?.type==='globe.selection'){
    window.dispatchEvent(new CustomEvent('varuna:selection',{detail:d}))
    const selection=d.geometry?.type==='Point'?d.geometry.coordinates:d.properties?.representative
    const [lon,lat]=Array.isArray(selection)?selection:[NaN,NaN]
    if(Number.isFinite(lat)&&Number.isFinite(lon)&&Math.abs(lat)<=90&&Math.abs(lon)<=180){
     const label=typeof d.label==='string'?d.label:'Earth selection'
     const name=/^[-+\d]/.test(label)?'Map pin':label.split(',')[0].slice(0,70)
     window.dispatchEvent(new CustomEvent('varuna:pick',{detail:{id:`earth-${lat}-${lon}`,name,region:label,latitude:lat,longitude:lon}}))
    }
    else if(d.label==='India')window.dispatchEvent(new CustomEvent('varuna:pick',{detail:{id:'india',name:'India',region:'Country selection',latitude:22.97,longitude:78.65}}))
   }
  }
  window.addEventListener('message',listen)
  setSrc('/earth-view?trusted_origin='+encodeURIComponent(origin()))
  return ()=>window.removeEventListener('message',listen)
 },[])
 useEffect(()=>{
  if(!ready||!command)return
  const p:Record<string,unknown>=command.payload
  if(command.action==='fly_to')send('fly_to',{latitude:p.latitude,longitude:p.longitude,altitude_m:p.altitude_m},command.request_id)
  else if(command.action==='set_time')window.dispatchEvent(new CustomEvent(reload,{detail:p.day}))
  else if(command.action==='compare_views'){window.dispatchEvent(new CustomEvent(reload,{detail:isReplay(timeISO)?timeISO:'2024-08-26'}));send('compare_views',p,command.request_id)}
  else if(command.action==='set_layer'){setChatLayer(String(p.layer));window.dispatchEvent(new CustomEvent(layerChange,{detail:p.layer}))}
  else if(command.action==='highlight_region'){
   if(p.region==='India')send('highlight_region',{country_codes:['IND']},command.request_id)
   if(p.region==='Gujarat')send('fly_to',{latitude:22.75,longitude:71.5,zoom:.2},command.request_id)
  }
  else if(command.action==='add_markers'&&Array.isArray(p.markers))send(command.action,{markers:p.markers.map(m=>({...m,label:m.name}))},command.request_id)
  else if(['clear_markers','reset_view','play_timeline','pause_timeline','show_weather_simulation','clear_weather_simulation'].includes(command.action))send(command.action,p,command.request_id)
 },[ready,command])
 useEffect(()=>{
  if(!ready)return
  send('set_time',{timestamp:timeISO+'T00:00:00Z'})
  const ctrl=new AbortController()
  const replay=isReplay(timeISO)
  const lookup:Record<string,string>=replay?{rainfall:'raw',corrected_rainfall:'corrected',monsoon_regime:'regime',forecast_uncertainty:'upper'}:{rainfall:'rain',temperature:'temp',wind:'wind',clouds:'clouds',humidity:'humidity',pressure:'pressure',rainfall_probability:'pop'}
  const enabled=new Set<string>(layers.filter(l=>l.enabled).map(l=>l.id==='cloud'?'clouds':l.id))
  if(chatLayer)enabled.add(chatLayer)
  if(replay&&forecastMode==='corrected'&&enabled.delete('rainfall'))enabled.add('corrected_rainfall')
  const earth=()=> (frame.current?.contentWindow as (Window & {VARUNA_EARTH?:any})|null)?.VARUNA_EARTH
  async function load(key:string){
   const d=await get('weather/layers?key='+lookup[key]+(replay?'&day='+timeISO:'&lat='+location.latitude+'&lon='+location.longitude),undefined,ctrl.signal)
   const collection={type:'FeatureCollection',features:d.data.features}
   return {source:d.source.join(' / '),timestamp:d.valid_at,units:d.data.units,features:collection,issuedAt:d.issued_at,lead:d.data.features[0]?.properties.lead_h}
  }
  async function update(){
   const api=earth()
   if(!api)return
   for(const key of ['rainfall','corrected_rainfall','temperature','wind','clouds','humidity','pressure','rainfall_probability','monsoon_regime','forecast_uncertainty']){
    try{api.setLayer(key,{visible:false})}catch{}
   }
   const wanted=[...enabled].filter(k=>lookup[k]&&(replay||timeISO===dateNow()))
   const results=await Promise.allSettled(wanted.map(async key=>[key,await load(key)] as const))
   if(ctrl.signal.aborted)return
   let count=0
   for(const result of results)if(result.status==='fulfilled'){
    const [k,v]=result.value
    try{api.setWeatherData({layers:{[k]:v}});api.setLayer(k,{visible:true,opacity:.8});count++}catch{}
   }
   setStatus(replay?'GFS replay · 24-hour accumulation':count?'Selected-point forecast':'No verified overlay for this selection')
  }
  void update()
  return ()=>ctrl.abort()
 },[ready,location.latitude,location.longitude,timeISO,layers,forecastMode,chatLayer])
 useEffect(()=>{
  if(!ready)return
  const markers=(e:Event)=>{const m=(e as CustomEvent).detail;send('clear_markers',{});if(m.length)send('add_markers',{markers:m})}
  window.addEventListener('varuna:assets',markers)
  return ()=>window.removeEventListener('varuna:assets',markers)
 },[ready])
 return <><iframe ref={frame} title="VARUNA interactive Earth" src={src||undefined} onLoad={()=>frame.current?.contentWindow?.postMessage({type:'globe.ping',version:'1.0'},origin())} style={{border:0,width:'100%',height:'100%'}}/><output className="earth-status">{status}</output></>
}
function Chat({open,onOpenChange,location,onGlobeCommand,timeISO}:ChatSlotProps & {timeISO?:string}){
 const safeName=location.name.normalize('NFC').replace(/[^\p{L}\p{M}\p{N} .,\x27-]/gu,'').trim().slice(0,70)
 const globe:GlobeState={selected_location:{name:safeName||'Map pin',latitude:location.latitude,longitude:location.longitude},time:timeISO&&isReplay(timeISO)?timeISO:undefined}
 return <><button hidden={open} type="button" className="chat-launch btn" onClick={()=>onOpenChange(true)}>Ask VARUNA</button><section hidden={!open} className="panel integrated-chat"><button className="btn small" onClick={()=>onOpenChange(false)}>Close assistant</button><VarunaChat baseUrl="" globe={globe} onCommand={(c:GlobeCommand)=>onGlobeCommand(c)}/></section></>
}
function Weather({data,mode,onModeChange,onAsk,onToggleSave,saved,timeISO}:WeatherSlotProps & {timeISO?:string}){
 const [result,set]=useState<{current?:any; forecast?:any; error?:boolean}>({})
 const replay=isReplay(timeISO||'')
 useEffect(()=>{
  const c=new AbortController()
  const q='?lat='+data.location.latitude+'&lon='+data.location.longitude
  set({})
  if(!replay&&timeISO&&timeISO!==dateNow()){set({error:true});return}
  void (replay?get('weather/corrected'+q+'&day='+timeISO,undefined,c.signal).then(forecast=>({forecast})):Promise.allSettled(['current','forecast'].map(p=>get('weather/'+p+q,undefined,c.signal))).then(([a,b])=>({current:a.status==='fulfilled'?a.value:undefined,forecast:b.status==='fulfilled'?b.value:undefined,error:a.status==='rejected'&&b.status==='rejected'}))).then(r=>{if(!c.signal.aborted)set(r)}).catch(()=>{if(!c.signal.aborted)set({error:true})})
  return ()=>c.abort()
 },[data.location.latitude,data.location.longitude,timeISO,replay])
 const {current,forecast,error}=result
 const r=replay?forecast?.data:forecast?.data?.rows?.[0]
 const c=current?.data?.rows?.[0]
 const val=(v:unknown,unit:string)=>typeof v==='number'?v.toFixed(1)+' '+unit:'Unavailable'
 return <section className="panel integrated-weather"><header className="panel-h"><h2>{data.location.name}</h2><button className="btn small" onClick={onToggleSave}>{saved?'Saved':'Save'}</button></header>
 <p className="muted small">{replay?'Historical replay · experimental correction':current?.source?.join(' / ')||'Weather service'}</p>
 {!replay&&<p className="temperature">{val(c?.temp,'°C')}</p>}
 <div className="weather-switch">{(['raw','corrected'] as const).map(m=><button className="btn small" aria-pressed={mode===m} key={m} onClick={()=>onModeChange(m)}>{m==='raw'?'Raw':'AI-corrected'}</button>)}</div>
 <dl><div><dt>Forecast rainfall</dt><dd>{val(mode==='corrected'?r?.corrected:replay?r?.raw:r?.rain,'mm')}</dd></div>
 {replay?<><div><dt>Satellite estimate</dt><dd>{val(r?.observed,'mm')}</dd></div><div><dt>Corrected minus raw</dt><dd>{val(r?.delta,'mm')}</dd></div><div><dt>Experimental interval</dt><dd>{r?val(r.lower,'mm')+' – '+val(r.upper,'mm'):'Unavailable'}</dd></div></>:<div><dt>Accumulation</dt><dd>{val(r?.period_h,'h')}</dd></div>}</dl>
 <p className="small muted">{error?'Weather unavailable for this place or date':r?.valid_at||c?.valid_at||'Loading weather…'}</p>
 {replay&&<p className="small muted">Held-out MAE 12.90 → 10.86 mm. Heavy events detected 0 of 72 by the correction.</p>}
 <button className="btn small" onClick={()=>window.dispatchEvent(new CustomEvent(reload,{detail:replay?dateNow():'2024-08-26'}))}>{replay?'Return to live':'Replay August 2024'}</button> <button className="btn small" onClick={onAsk}>Ask</button></section>
}
function Risk(props:RiskSlotProps){
 const [state,set]=useState<any>(null)
 const [issue,fail]=useState('')
 const [label,setLabel]=useState('')
 async function load(percent?:number){
  try{
   fail('')
   const q=percent===undefined?{}:{rainfall_change_pct:percent}
   const [raw,corrected]=await Promise.all((['raw','corrected'] as const).map(model=>get('risk/'+(percent===undefined?'exposure':'scenario'),{...q,model})))
   const a=percent===undefined?raw.data.selected:raw.data.scenario
   const b=percent===undefined?corrected.data.selected:corrected.data.scenario
   const features=corrected.data.geojson.features
   const rawValues=new Map(raw.data.geojson.features.map((f:any)=>[f.properties.asset_id,f.properties.exposure_status==='exposed'?f.properties.asset_value:0]))
   set({currency:'₹',unit:'m',isFixture:true,totalAssetValue:a.total_asset_value/1e6,exposedRaw:a.exposed_value/1e6,exposedCorrected:b.exposed_value/1e6,locations:features.map((f:any)=>({name:f.properties.asset_name,priority:f.properties.exposure_status==='exposed'?'high':'low',exposedRaw:Number(rawValues.get(f.properties.asset_id)||0)/1e6,exposedCorrected:(f.properties.exposure_status==='exposed'?f.properties.asset_value:0)/1e6}))})
   setLabel(percent===undefined?'Synthetic Gujarat cotton portfolio':`Hypothetical ${percent>=0?'+':''}${percent}% · synthetic inputs`)
   return true
  }catch{fail('Risk engine unavailable');return false}
 }
 useEffect(()=>{if(props.open&&!state)void load()},[props.open])
 function showAssets(){
  void get('risk/portfolios/demo-gujarat-cotton').then(d=>{
   window.dispatchEvent(new CustomEvent('varuna:assets',{detail:d.data.assets.map((a:any)=>({id:a.asset_id,latitude:a.latitude,longitude:a.longitude,label:a.asset_name}))}))
  }).catch(()=>fail('Asset locations unavailable'))
 }
 if(!state)return <section className="panel integrated-weather"><button className="btn" onClick={()=>props.onOpenChange(!props.open)}>Financial risk</button>{props.open&&<p>{issue||'Loading portfolio…'}</p>}</section>
 return <div><RiskPanel {...props} data={state} loading={false} onRunScenario={async p=>{if(!await load(p))throw Error('Risk unavailable')}}/>{props.open&&<div className="panel risk-foot"><span>{issue||label}</span><button className="btn small" onClick={showAssets}>Show assets on Earth</button></div>}</div>
}
export default function Integrated(){
 return <AppShell slots={{Earth,Chat,Weather,Risk}} dataSource="openweather" operatingMode="live"/>
}
