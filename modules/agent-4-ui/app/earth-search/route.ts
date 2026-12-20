import {NextRequest} from 'next/server'

export async function GET(request:NextRequest) {
 const name=request.nextUrl.searchParams.get('q')?.trim()??''
 if(name.length<2||name.length>85)return Response.json({error:'Enter a place name between 2 and 85 characters.'},{status:400})
 const url=new URL('https://geocoding-api.open-meteo.com/v1/search')
 url.search=new URLSearchParams({name,count:'6',language:'en',format:'json'}).toString()
 try {
  const upstream=await fetch(url,{signal:AbortSignal.timeout(5000),next:{revalidate:3600}})
  if(!upstream.ok)throw Error('Geocoder unavailable')
  const data=await upstream.json()
  const places=(data.results??[]).filter((r:Record<string,unknown>)=>
   Number.isFinite(r.latitude)&&Number.isFinite(r.longitude)&&typeof r.name==='string'
  ).map((r:Record<string,unknown>)=>({id:r.id,name:r.name,latitude:r.latitude,longitude:r.longitude,region:r.admin1??'',country:r.country??''}))
  return Response.json({places,source:'Open-Meteo / GeoNames'})
 } catch {
  return Response.json({error:'Online search is temporarily unavailable. You can still search countries or select a point on the globe.'},{status:503})
 }
}

