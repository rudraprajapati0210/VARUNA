export type Coordinates=[number,number]
export type Geometry={type:'Point';coordinates:Coordinates}|{type:'LineString';coordinates:Coordinates[]}|{type:'Polygon';coordinates:Coordinates[][]}|{type:'MultiPolygon';coordinates:Coordinates[][][]}
export type GlobeCommand={version:'1.0';type:'globe.command';request_id:string;action:string;payload:Record<string,unknown>}
export const replayStart='2024-08-15',replayEnd='2024-08-31',eventDay='2024-08-26'
export const weatherEffects=['cyclone','rain','wind','snow','thunderstorm','hail','fog'] as const
export type WeatherEffect=typeof weatherEffects[number]
export type WeatherScene={name:string;latitude:number;longitude:number;effects:WeatherEffect[]}
export const actions=new Set(['fly_to','set_layer','set_time','play_timeline','pause_timeline','highlight_region','add_markers','clear_markers','compare_views','reset_view','show_weather_simulation','clear_weather_simulation'])
export const layerNames:Record<string,string>={rainfall:'Rainfall',corrected_rainfall:'Corrected rainfall',rainfall_probability:'Precipitation probability',heavy_rainfall_probability:'Heavy-rain probability',temperature:'Temperature',humidity:'Humidity',pressure:'Pressure',wind:'Wind',clouds:'Cloud coverage',monsoon_regime:'Monsoon regime',forecast_uncertainty:'Forecast uncertainty',official_warnings:'Official warnings',asset_exposure:'Asset exposure',scenario:'Scenario',observed:'Satellite estimate'}
export function coords(lon:unknown,lat:unknown):Coordinates{
 if(typeof lon!=='number'||typeof lat!=='number'||!Number.isFinite(lon)||!Number.isFinite(lat)||Math.abs(lon)>180||Math.abs(lat)>90)throw Error('Invalid coordinates')
 return [lon,lat]
}
export function dayOf(value:unknown){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}(?:T.*)?$/.test(value))throw Error('Expected an ISO date')
 const date=new Date(value)
 if(!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==value.slice(0,10))throw Error('Invalid UTC date')
 return value.slice(0,10)
}
export function drawing(points:Coordinates[],mode:'point'|'route'|'polygon'):Geometry{
 const positions=points.map(([x,y])=>coords(x,y))
 if(mode==='point'&&positions.length===1)return {type:'Point',coordinates:positions[0]}
 if(mode==='route'&&positions.length>=2)return {type:'LineString',coordinates:positions}
 if(mode==='polygon'&&positions.length>=3&&new Set(positions.map(p=>p.join(','))).size>=3)return {type:'Polygon',coordinates:[[...positions,positions[0]]]}
 throw Error('Add more distinct points')
}
export function parseCommand(input:unknown):GlobeCommand{
 if(!input||typeof input!=='object')throw Error('Invalid command')
 const c=input as Partial<GlobeCommand>
 if(c.version!=='1.0'||c.type!=='globe.command'||typeof c.request_id!=='string'||!c.request_id||c.request_id.length>128||!c.action||!actions.has(c.action)||!c.payload||typeof c.payload!=='object'||Array.isArray(c.payload))throw Error('Unsupported command')
 const p=c.payload
 if(c.action==='fly_to'){
  coords(p.longitude,p.latitude)
  for(const key of ['altitude_m','zoom'])if(p[key]!==undefined&&(typeof p[key]!=='number'||!Number.isFinite(p[key])||Number(p[key])<=0||Number(p[key])>30000000))throw Error('Invalid camera distance')
 }
 if(c.action==='set_time')dayOf(p.day??p.timestamp)
 if(c.action==='set_layer'&&(!Object.hasOwn(layerNames,String(p.layer))||(p.visible!==undefined&&typeof p.visible!=='boolean')||(p.opacity!==undefined&&(typeof p.opacity!=='number'||!Number.isFinite(p.opacity)||p.opacity<0||p.opacity>1))))throw Error('Invalid layer settings')
 if(c.action==='add_markers'){
  if(!Array.isArray(p.markers)||!p.markers.length||p.markers.length>200)throw Error('Invalid marker count')
  for(const marker of p.markers){if(!marker||typeof marker!=='object')throw Error('Invalid marker');coords(marker.longitude,marker.latitude)}
 }
 if(c.action==='show_weather_simulation'){
  coords(p.longitude,p.latitude)
  if(typeof p.name!=='string'||!p.name.trim()||p.name.length>70||
     !Array.isArray(p.effects)||p.effects.length<1||p.effects.length>4||
     p.effects.some(effect=>!weatherEffects.includes(effect)))throw Error('Invalid weather simulation')
 }
 return c as GlobeCommand
}

