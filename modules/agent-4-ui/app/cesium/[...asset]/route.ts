import {createReadStream} from 'node:fs'
import {stat} from 'node:fs/promises'
import {extname,join} from 'node:path'
import {Readable} from 'node:stream'
const content:Record<string,string>={'.jpg':'image/jpeg','.png':'image/png','.svg':'image/svg+xml','.xml':'application/xml','.json':'application/json','.js':'text/javascript','.wasm':'application/wasm'}
const directories=new Set(['Assets','Workers','ThirdParty','Widgets'])
export async function GET(_request:Request,{params}:{params:Promise<{asset:string[]}>}){
 const {asset}=await params
 const bundle=asset.length===1&&asset[0]==='Cesium.js'
 if((!bundle&&!directories.has(asset[0]))||asset.some(part=>!/^[-\w.]+$/.test(part)||part.startsWith('.')))return new Response(null,{status:404})
 const filename=join(process.cwd(),'node_modules','cesium','Build','Cesium',...asset)
 const mime=content[extname(filename)]
 if(!mime)return new Response(null,{status:404})
 const file=await stat(filename).catch(()=>null)
 if(!file?.isFile())return new Response(null,{status:404})
 return new Response(Readable.toWeb(createReadStream(filename)) as ReadableStream,{headers:{'Content-Type':mime,'Content-Length':String(file.size),'Cache-Control':'public, max-age=86400'}})
}

