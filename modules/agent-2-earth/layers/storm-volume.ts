import type { WeatherEffect, WeatherScene } from '../commands/protocol'

export type Vector = [number, number, number]
type Cloud = { center:Vector; size:Vector; phase:number; brightness:number }
type Precipitation = Extract<WeatherEffect,'rain'|'snow'|'hail'|'wind'>
type Particle = { kind:Precipitation; center:Vector; phase:number; drift:number }
const tau=2*Math.PI
const earthRadius=6_371_000
const fraction=(value:number)=>value-Math.floor(value)
function noise(seed:number){return fraction(Math.sin(seed*127.1+311.7)*43758.5453)}
export function surfaceOffset(x:number,y:number){return -(x*x+y*y)/(2*earthRadius)}
export function sceneRadius(effects:WeatherEffect[]){
 return effects.includes('cyclone')?225_000:effects.includes('thunderstorm')?48_000:29_000
}
export function createStorm(scene:WeatherScene){
 const volume=sceneRadius(scene.effects)
 const effects=new Set(scene.effects)
 const cyclone=effects.has('cyclone'), thunder=effects.has('thunderstorm')
 const storm=cyclone||thunder
 if(storm)effects.add('rain')
 if(cyclone)effects.add('wind')
 const direction=scene.latitude<0?-1:1
 const clouds:Cloud[]=[]
 const hasClouds=storm||effects.has('rain')||effects.has('snow')||effects.has('hail')||effects.has('fog')
 if(hasClouds)for(let i=0;i<(cyclone?88:38);i++){
  const spread=noise(i+1),detail=noise(i+169),phase=noise(i+34)
  let x:number,y:number
  if(cyclone){
   const arm=i%3,along=(Math.floor(i/3)/30)
   const angle=arm*tau/3+direction*(along*4.3)+(spread-.5)*.32
   const radius=volume*(.12+along*.85)+(detail-.5)*15000
   x=radius*Math.cos(angle);y=radius*Math.sin(angle)
  }else{
   const angle=phase*tau,radius=volume*.82*Math.sqrt(spread)
   x=radius*Math.cos(angle);y=radius*Math.sin(angle)
  }
  const mist=effects.has('fog')&&!storm
  const height=mist?350+detail*480:cyclone?4000+phase*8500:thunder?3200+phase*10800:2400+phase*4200
  const span=(cyclone?26000:13500)*(.7+phase*.85)
  clouds.push({center:[x,y,height],size:[span,span*(mist?.25:.48),span*(mist?.35:.7)],phase,brightness:.56+detail*.34})
 }
 const particles:Particle[]=[]
 const kinds=['rain','snow','hail','wind'] as const
 for(const kind of kinds){
  if(!effects.has(kind))continue
  const count=kind==='snow'?260:kind==='rain'?155:kind==='hail'?140:58
  for(let i=0;i<count;i++){
   const seed=(kinds.indexOf(kind)+1)*1000+i
   const angle=tau*noise(seed),r=volume*Math.sqrt(noise(seed+103))*0.82
   const x=r*Math.cos(angle),y=r*Math.sin(angle)
   if(cyclone&&r<21000)continue
   particles.push({kind,center:[x,y,0],phase:noise(seed+245),drift:noise(seed+46)})
  }
 }
 return {volume,cyclone,thunder,direction,clouds,particles}
}
export function cloudPosition(cloud:Cloud,t:number,rotation:number):Vector {
 const [x,y,z]=cloud.center
 return [
  x*Math.cos(rotation)-y*Math.sin(rotation)+Math.sin(t*.08)*2400,
  x*Math.sin(rotation)+y*Math.cos(rotation)+Math.sin(t*.07)*950,
  z+Math.sin(t*.91+cloud.phase*tau)*240,
 ]
}
export function particlePosition(particle:Particle,t:number,rotation:number):{head:Vector;tail:Vector}{
 const [cx,cy]=particle.center
 const wind=particle.kind==='wind',snow=particle.kind==='snow'
 const cycle=fraction(particle.phase+t*(snow?.18:wind?.21:1.12))
 const x=cx*Math.cos(rotation)-cy*Math.sin(rotation)+(wind?(cycle-.5)*25000:(1-cycle)*1900)+Math.sin(t+particle.drift*tau)*(snow?1700:270)
 const y=cx*Math.sin(rotation)+cy*Math.cos(rotation)+particle.drift*1100
 const z=wind?1400+particle.drift*3900:200+(1-cycle)*(snow?6800:10000)
 return {head:[x,y,z],tail:[x+(wind?6900:380),y+(wind?1400:150),z+(wind?180:2600)]}
}

