import {expect,test} from 'bun:test'
import {cloudPosition,createStorm,particlePosition,sceneRadius,surfaceOffset} from '../layers/storm-volume'
const florida={name:'Florida',latitude:27.8,longitude:-81.7,effects:['cyclone'] as const}
test('cyclone places cloud bands around an open eye at different altitudes',()=>{
 const storm=createStorm({...florida,effects:[...florida.effects]})
 expect(storm.clouds.length).toBeGreaterThan(60)
 expect(storm.clouds.every(c=>Math.hypot(c.center[0],c.center[1])>12000)).toBe(true)
 expect(new Set(storm.clouds.map(c=>Math.round(c.center[2]/1000))).size).toBeGreaterThan(5)
 expect(storm.particles.some(p=>p.kind==='rain')).toBe(true)
 expect(storm.particles.some(p=>p.kind==='wind')).toBe(true)
 expect(sceneRadius(['cyclone'])).toBeGreaterThan(sceneRadius(['snow']))
 expect(cloudPosition(storm.clouds[20],0,0)).not.toEqual(cloudPosition(storm.clouds[20],2,.1))
})
test('precipitation descends and the storm follows Earth curvature',()=>{
 const sample={kind:'rain' as const,center:[3000,2000,0] as [number,number,number],phase:.2,drift:.5}
 const first=particlePosition(sample,0,0),next=particlePosition(sample,.1,0)
 expect(next.head[2]).toBeLessThan(first.head[2])
 expect(next.tail[2]).toBeGreaterThan(next.head[2])
 expect(surfaceOffset(0,0)).toBeCloseTo(0)
 expect(surfaceOffset(200000,0)).toBeLessThan(-3000)
})
test('Southern Hemisphere reverses rotation and fog remains close to the terrain',()=>{
 expect(createStorm({...florida,latitude:-27.8,effects:['cyclone']}).direction).toBe(-1)
 const fog=createStorm({...florida,effects:['fog']})
 expect(fog.clouds.every(c=>c.center[2]<1000)).toBe(true)
 expect(fog.particles).toHaveLength(0)
})

