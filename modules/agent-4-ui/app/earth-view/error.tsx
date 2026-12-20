"use client"
import {useEffect} from 'react'
export default function EarthError({reset}:{reset:()=>void}){
 useEffect(()=>{
  if(window.parent!==window)window.parent.postMessage({type:'globe.error'},window.location.origin)
 },[])
 return <main className="de"><section className="de-fallback">
  <h1>Earth viewer unavailable</h1>
  <p><a href="/earth-fallback">Open the flat world map</a> · <a href="/earth-replay/2024-08-26">Open the rainfall archive</a></p>
  <button onClick={reset}>Retry Cesium</button>
 </section></main>
}

