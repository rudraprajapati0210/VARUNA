"use client"

import {Cesium as C,React} from '../../agent-4-ui/components/earth-runtime'
import type {WeatherEffect,WeatherScene} from '../commands/protocol'
import {cloudPosition,createStorm,particlePosition,surfaceOffset,type Vector} from '../layers/storm-volume'
import './weather-simulation.css'

const {useEffect,useRef,useState}=React
const labels:Record<WeatherEffect,string>={cyclone:'Cyclone',rain:'Rain',wind:'Strong wind',snow:'Snow',thunderstorm:'Thunderstorm',hail:'Hail',fog:'Fog'}

export default function WeatherSimulation({viewer,scene,onClose}:{
 viewer:InstanceType<typeof C.Viewer>;scene:WeatherScene;onClose:()=>void
}){
 const [paused,setPaused]=useState(false)
 const pausedRef=useRef(false)
 useEffect(()=>{
  const earth=viewer.scene
  const storm=createStorm(scene)
  const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const origin=C.Cartesian3.fromDegrees(scene.longitude,scene.latitude)
  const transform=C.Transforms.eastNorthUpToFixedFrame(origin)
  const cloudGroup=earth.primitives.add(new C.CloudCollection({noiseDetail:13}))
  const pointGroup=earth.primitives.add(new C.PointPrimitiveCollection({modelMatrix:transform}))
  const lineGroup=earth.primitives.add(new C.PolylineCollection({modelMatrix:transform}))
  const local=([x,y,z]:Vector)=>new C.Cartesian3(x,y,z+surfaceOffset(x,y))
  const world=(position:Vector)=>C.Matrix4.multiplyByPoint(transform,local(position),new C.Cartesian3())
  const clouds=storm.clouds.map(spec=>cloudGroup.add({
   position:world(spec.center),
   scale:new C.Cartesian2(spec.size[0]*1.5,spec.size[1]*1.7),
   maximumSize:new C.Cartesian3(...spec.size),
   slice:0.36+spec.phase*.44,
   color:C.Color.fromCssColorString(storm.thunder?'#bbc6d5':'#eaf2f8'),
   brightness:spec.brightness,
  }))
  const samples=storm.particles.map(spec=>{
   const {head,tail}=particlePosition(spec,0,0)
   if(spec.kind==='rain'||spec.kind==='wind'){
    const color=spec.kind==='rain'?C.Color.fromCssColorString('#9dcbf5'):C.Color.fromCssColorString('#bcebdc')
    const line=lineGroup.add({
     positions:[local(head),local(tail)],
     width:spec.kind==='rain'?1.3:1.6,
     material:C.Material.fromType('Color',{color:color.withAlpha(.48+spec.drift*.32)}),
    })
    return {spec,line}
   }
   const point=pointGroup.add({
    position:local(head),pixelSize:(spec.kind==='hail'?2.8:2)+spec.drift*2,
    color:C.Color.WHITE.withAlpha(.62+spec.drift*.33),
   })
   return {spec,point}
  })
  const lightning=storm.thunder&&!reduce?lineGroup.add({
   positions:[[12000,5000,10500],[10100,4400,8100],[11400,3900,6500],[9600,3100,4100],[10300,2200,3200],[9000,1900,350]].map(position=>local(position as Vector)),
   width:3.2,show:false,material:C.Material.fromType('Color',{color:C.Color.fromCssColorString('#dceeff')}),
  }):null
  let elapsed=0,last=performance.now(),frame=0
  function animate(now:number){
   if(viewer.isDestroyed())return
   if(now-last>=1000/24){
    const delta=Math.min(now-last,100)/1000
    last=now
    if(!pausedRef.current){
     elapsed+=delta
     const rotation=storm.cyclone?elapsed*.032*storm.direction:0
     clouds.forEach((cloud,index)=>{cloud.position=world(cloudPosition(storm.clouds[index],elapsed,rotation))})
     for(const sample of samples){
      const {head,tail}=particlePosition(sample.spec,elapsed,rotation)
      if(sample.line)sample.line.positions=[local(head),local(tail)]
      if(sample.point)sample.point.position=local(head)
     }
     if(lightning)lightning.show=elapsed%7>5.74&&elapsed%7<5.86
     earth.requestRender()
    }
   }
   frame=requestAnimationFrame(animate)
  }
  if(!reduce)frame=requestAnimationFrame(animate)
  earth.requestRender()
  return ()=>{
   cancelAnimationFrame(frame)
   if(!viewer.isDestroyed()){
    earth.primitives.remove(cloudGroup)
    earth.primitives.remove(pointGroup)
    earth.primitives.remove(lineGroup)
    earth.requestRender()
   }
  }
 },[viewer,scene])
 return <section className="weather-sim-card" aria-label="Weather simulation">
   <small>Illustrative 3D simulation · no forecast data</small>
   <strong>{scene.name}</strong>
   <span>{scene.effects.map(effect=>labels[effect]).join(' + ')}</span>
   <div><button onClick={()=>{pausedRef.current=!paused;setPaused(!paused)}} aria-pressed={paused}>{paused?'Resume':'Pause'}</button><button onClick={onClose}>Stop</button></div>
  </section>
}

