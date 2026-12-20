"use client"
import dynamic from 'next/dynamic'
import {useEffect,useState} from 'react'
import {loadCesium} from '../../components/earth-runtime'
import 'cesium/Build/Cesium/Widgets/widgets.css'
import '../../../agent-2-earth/components/earth.css'
const DigitalEarth=dynamic(()=>import('../../../agent-2-earth/components/DigitalEarth'),{ssr:false})
export default function Page(){
 const [ready,setReady]=useState(false)
 const [failed,setFailed]=useState(false)
 useEffect(()=>{
  let active=true
  loadCesium().then(()=>{if(active)setReady(true)}).catch(()=>{
   if(active){
    setFailed(true)
    if(window.parent!==window)window.parent.postMessage({type:'globe.error'},window.location.origin)
   }
  })
  return ()=>{active=false}
 },[])
 if(ready)return <DigitalEarth/>
 return <main className="de"><section className="de-fallback">
  <h1>{failed?'Cesium unavailable':'Loading Earth'}</h1>
  <p><a href="/earth-fallback">Open the flat world map</a> · <a href="/earth-replay/2024-08-26">Open the rainfall archive</a></p>
 </section></main>
}

