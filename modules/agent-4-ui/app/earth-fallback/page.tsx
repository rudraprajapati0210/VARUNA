export default function FlatEarth() {
 return (
  <main style={{minHeight:'100dvh',background:'#081827',color:'#f1f9fa',padding:'clamp(18px,5vw,48px)'}}>
   <div style={{maxWidth:1200,margin:'auto'}}>
    <h1>Planet Earth</h1>
    <p>Flat world map for browsers without WebGL.</p>
    <figure style={{margin:'24px 0'}}>
     {/* eslint-disable-next-line @next/next/no-img-element */}
     <img src="/earth-assets/blue-marble.jpg" width={4096} height={2048} alt="NASA Blue Marble satellite composite of the Earth" style={{display:'block',width:'100%',height:'auto',borderRadius:8}}/>
     <figcaption>NASA Blue Marble · shaded relief and ocean bathymetry</figcaption>
    </figure>
    <nav style={{display:'flex',gap:20}}><a href="/earth-view">Retry 3D Earth</a><a href="/earth-replay/2024-08-26">Gujarat rainfall archive</a></nav>
   </div>
  </main>
 )
}
