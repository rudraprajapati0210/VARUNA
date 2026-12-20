import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
let input:Promise<Record<string,unknown>[]>|undefined
export async function GET(_request:Request,{params}:{params:Promise<{day:string}>}){
 const {day}=await params
 if(!/^2024-08-(1[5-9]|2\d|3[01])$/.test(day))return Response.json({error:'Replay date unavailable'},{status:404})
 input??=readFile(join(process.cwd(),'../agent-3-weather/fixtures/replay.json'),'utf8').then(JSON.parse)
 return Response.json((await input).filter(row=>String(row.issued_at).startsWith(day)),{headers:{'Cache-Control':'public, max-age=3600'}})
}

