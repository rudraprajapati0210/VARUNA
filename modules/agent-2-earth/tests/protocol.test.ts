import {test,expect} from 'bun:test'
import {coords,dayOf,drawing,parseCommand} from '../commands/protocol'
import {satelliteDetail,shouldShowDetailedImagery} from '../layers/satellite'
test('online imagery activates near Earth and can be disabled',()=>{
 expect(shouldShowDetailedImagery(true,19000000)).toBe(false)
 expect(shouldShowDetailedImagery(true,310000)).toBe(true)
 expect(shouldShowDetailedImagery(false,310000)).toBe(false)
 expect(shouldShowDetailedImagery(true,Infinity)).toBe(false)
 expect(satelliteDetail.url).toContain('/{z}/{y}/{x}.jpg')
})
const command=(action:string,payload:unknown)=>({version:'1.0',type:'globe.command',request_id:'test',action,payload})
test('weather simulations accept only mapped effects and a valid anchor',()=>{
 const payload={name:'Florida',latitude:27.8,longitude:-81.7,effects:['cyclone','rain']}
 expect(parseCommand(command('show_weather_simulation',payload)).payload.effects).toEqual(payload.effects)
 expect(()=>parseCommand(command('show_weather_simulation',{...payload,effects:['unknown']}))).toThrow()
 expect(()=>parseCommand(command('show_weather_simulation',{...payload,latitude:91}))).toThrow()
 expect(parseCommand(command('clear_weather_simulation',{})).action).toBe('clear_weather_simulation')
})
test('validates camera, altitude and action',()=>{
 expect(parseCommand(command('fly_to',{latitude:23,longitude:72,altitude_m:500000})).action).toBe('fly_to')
 expect(()=>parseCommand(command('fly_to',{latitude:92,longitude:72}))).toThrow()
 expect(()=>parseCommand(command('fly_to',{latitude:23,longitude:72,altitude_m:-1}))).toThrow()
 expect(()=>parseCommand(command('run_js',{}))).toThrow()
})
test('validates date and layer settings',()=>{
 expect(dayOf('2024-08-26T00:00:00Z')).toBe('2024-08-26')
 expect(()=>dayOf('2024-02-31')).toThrow()
 expect(()=>parseCommand(command('set_layer',{layer:'rainfall',opacity:2}))).toThrow()
 expect(()=>parseCommand(command('set_layer',{layer:'unknown'}))).toThrow()
})
test('emits coordinate-ordered GeoJSON and closes polygon',()=>{
 expect(coords(72,23)).toEqual([72,23])
 expect(drawing([[72,23],[73,23]],'route').type).toBe('LineString')
 expect(drawing([[72,23],[73,23],[73,24]],'polygon')).toEqual({type:'Polygon',coordinates:[[[72,23],[73,23],[73,24],[72,23]]]})
 expect(()=>drawing([[72,23],[72,23],[72,23]],'polygon')).toThrow()
})
test('rejects malformed markers',()=>{
 expect(()=>parseCommand(command('add_markers',{markers:[{latitude:1,longitude:191}]}))).toThrow()
 expect(()=>parseCommand(command('add_markers',{markers:[]}))).toThrow()
})

