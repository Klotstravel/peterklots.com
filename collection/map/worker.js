// prepares the detailed outlines away from the page, so the map stays responsive
importScripts('d3.min.js','topojson-client.min.js');self.window=self;importScripts('w10.js');
const raw=(x,y)=>[x,1.25*Math.log(Math.tan(Math.PI/4+.4*y))];
const path=d3.geoPath(d3.geoProjection(raw).rotate([-11,0]).scale(1000/(2*Math.PI)).translate([500,0]).precision(.1));
for(const f of topojson.feature(W10,W10.objects.countries).features){
 if(f.properties.name==='Antarctica')continue;const g=f.geometry,polys=g.type==='Polygon'?[g.coordinates]:g.coordinates;
 const s={type:'MultiPolygon',coordinates:polys.filter(p=>d3.geoArea({type:'Polygon',coordinates:p})<2*Math.PI)};
 postMessage({n:f.properties.name,d:path(s)||'',b:path.bounds(s)})}
postMessage(null);
