import type * as CesiumTypes from 'cesium'
export let Cesium: typeof CesiumTypes
let pending: Promise<void> | undefined
export function loadCesium() {
  if (Cesium) return Promise.resolve()
  if (pending) return pending
  const host=window as Window & {CESIUM_BASE_URL?:string;Cesium?:typeof CesiumTypes}
  host.CESIUM_BASE_URL='/cesium/'
  pending=new Promise<void>((resolve,reject)=>{
    const script=document.createElement('script')
    script.src='/cesium/Cesium.js'
    const fail=()=>{clearTimeout(timeout);script.remove();pending=undefined;reject(new Error('Cesium browser bundle could not load'))}
    const timeout=setTimeout(fail,12000)
    script.onerror=fail
    script.onload=()=>{
      if(!host.Cesium?.Viewer){fail();return}
      clearTimeout(timeout)
      Cesium=host.Cesium
      resolve()
    }
    document.head.append(script)
  })
  return pending
}
export {default as React} from 'react'
export {feature} from 'topojson-client'
export {default as countries} from 'world-atlas/countries-110m.json'

