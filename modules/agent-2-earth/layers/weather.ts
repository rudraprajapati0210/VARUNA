import {Cesium as C} from '../../agent-4-ui/components/earth-runtime'
import {coords,type Coordinates} from '../commands/protocol'
export type Sample={geometry:{type:'Point';coordinates:Coordinates};properties:{value:number|string|null;u?:number;v?:number}}
export type LayerData={source:string;timestamp:string;units:string;features:{type:'FeatureCollection';features:Sample[]};issuedAt?:string;lead?:number}
type Viewer=InstanceType<typeof C.Viewer>
export const rainColors=['#5899b3','#50c7c2','#dddf86','#f69b52','#ec6060']
export const rainStops=[0,2.5,16,32,64.5]
export function colorFor(id:string,value:number|string){
 if(typeof value==='string')return '#b2b1eb'
 if(id==='difference')return value<0?'#62b4ed':value>0?'#ff9164':'#dadfe4'
 if(id.includes('rain')||id==='observed'||id==='forecast_uncertainty')return rainColors[rainStops.reduce((last,v,i)=> value>=v?i:last,0)]
 if(id==='temperature')return value<15?'#72bcff':value<30?'#ffe495':'#fb8760'
 return '#64dce0'
}
export function drawSamples(viewer:Viewer,id:string,data:LayerData,alpha:number,density:number){
 const source=new C.CustomDataSource(id)
 for(const [i,f] of data.features.features.entries()){
  const [x,y]=coords(...f.geometry.coordinates), value=f.properties.value
  if(value===null)continue
  const color=C.Color.fromCssColorString(colorFor(id,value)).withAlpha(alpha)
  source.entities.add({position:C.Cartesian3.fromDegrees(x,y),point:{pixelSize:8,color,outlineWidth:1,outlineColor:C.Color.BLACK,disableDepthTestDistance:0},name:`${value} ${data.units}`})
  const {u,v}=f.properties
  if(id==='wind'&&typeof u==='number'&&typeof v==='number'&&Number.isFinite(u)&&Number.isFinite(v)&&i%Math.max(1,Math.round(100/density))===0){
   // East/north component times a common 20-minute advection interval.
   const end=[x+u*1200/(111320*Math.max(.1,Math.cos(y*Math.PI/180))),y+v*1200/110574]
   if(Math.abs(end[0])<=180&&Math.abs(end[1])<=90){
    const now=C.JulianDate.now()
    const material=new C.PolylineArrowMaterialProperty(color)
    source.entities.add({polyline:{positions:C.Cartesian3.fromDegreesArray([x,y,...end]),width:8,material}})
    const streak=new C.CallbackProperty(()=>{
     const t=((C.JulianDate.secondsDifference(C.JulianDate.now(),now)%2)+2)%2/2
     return C.Cartesian3.fromDegrees(x+(end[0]-x)*t,y+(end[1]-y)*t,80)
    },false)
    if(!window.matchMedia('(prefers-reduced-motion: reduce)').matches)source.entities.add({position:streak as never,point:{pixelSize:3,color}})
   }
  }
 }
 void viewer.dataSources.add(source)
 return source
}
export async function sampleTile(id:string,data:LayerData){
 const points=data.features.features
 const xs=points.map(f=>f.geometry.coordinates[0]),ys=points.map(f=>f.geometry.coordinates[1])
 const w=Math.min(...xs)-.25,e=Math.max(...xs)+.25,s=Math.min(...ys)-.25,n=Math.max(...ys)+.25
 if(!points.length||w < -180||e>180||s < -90||n>90)throw Error('No compatible sample bounds')
 const canvas=document.createElement('canvas');canvas.width=512;canvas.height=512
 const ctx=canvas.getContext('2d')
 if(!ctx)throw Error('Canvas unavailable')
 for(const f of points){
  const v=f.properties.value
  if(typeof v!=='number')continue
  const [x,y]=f.geometry.coordinates
  ctx.fillStyle=colorFor(id,v)
  ctx.beginPath();ctx.arc((x-w)/(e-w)*512,(n-y)/(n-s)*512,8,0,Math.PI*2);ctx.fill()
 }
 return C.SingleTileImageryProvider.fromUrl(canvas.toDataURL(),{rectangle:C.Rectangle.fromDegrees(w,s,e,n)})
}
export function difference(raw:LayerData,corrected:LayerData):LayerData{
 if(raw.timestamp!==corrected.timestamp||raw.units!==corrected.units||raw.issuedAt!==corrected.issuedAt)throw Error('Incompatible forecast windows')
 const values=new Map(raw.features.features.map(f=>[f.geometry.coordinates.join(','),f.properties.value]))
 if(values.size!==corrected.features.features.length)throw Error('Forecast grids differ')
 return {...corrected,source:corrected.source+' · corrected minus raw',features:{type:'FeatureCollection',features:corrected.features.features.map(f=>{
  const before=values.get(f.geometry.coordinates.join(',')),after=f.properties.value
  if(typeof before!=='number'||typeof after!=='number')throw Error('Missing paired rainfall sample')
  return {...f,properties:{value:after-before}}
 })}}
}

