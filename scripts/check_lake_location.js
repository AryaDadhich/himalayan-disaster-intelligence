// Paste into the Earth Engine Code Editor (code.earthengine.google.com) and click Run.
// Shows the lake seed point (red), the search box (yellow) and a late-summer
// Sentinel-2 image, so you can check the coordinates before running the Python script.
// Click anywhere on the map to print that point's lon/lat in the Console.
// Keep LAKE_SEED and BBOX the same as in src/hdi/glacial_lake_timeseries.py.

var LAKE_SEED = [77.2212, 32.5253];           // [lon, lat]
var BBOX = [77.19, 32.49, 77.27, 32.55];      // [west, south, east, north]
var YEAR = 2024;

var seed = ee.Geometry.Point(LAKE_SEED);
var box = ee.Geometry.Rectangle(BBOX);

function maskS2(img) {
  var scl = img.select('SCL');
  var bad = scl.eq(0).or(scl.eq(1)).or(scl.eq(3))
               .or(scl.eq(8)).or(scl.eq(9)).or(scl.eq(10));
  return img.updateMask(bad.not());
}

var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(box)
  .filterDate(YEAR + '-08-15', YEAR + '-10-15')
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60))
  .map(maskS2);

print('Scenes found:', s2.size());

var composite = s2.median();
var mndwi = composite.normalizedDifference(['B3', 'B11']);
var slope = ee.Terrain.slope(ee.Image('USGS/SRTMGL1_003'));

Map.centerObject(box, 13);
Map.setOptions('SATELLITE');
Map.addLayer(composite, {bands: ['B4', 'B3', 'B2'], min: 0, max: 3000}, 'Sentinel-2 true colour');
Map.addLayer(mndwi.gt(0.1).selfMask(), {palette: ['00bfff']}, 'Water (MNDWI > 0.1)', false);
// Red = water that the old slope filter (< 10 deg, SRTM 2000) would have thrown away.
Map.addLayer(mndwi.gt(0.1).and(slope.gte(10)).selfMask(), {palette: ['ff0000']},
             'Water removed by old slope filter', false);
Map.addLayer(ee.Image().paint(box, 0, 2), {palette: ['ffff00']}, 'Search box');
Map.addLayer(seed, {color: 'red'}, 'Lake seed point');

Map.onClick(function (coords) {
  print('Clicked: [' + coords.lon.toFixed(4) + ', ' + coords.lat.toFixed(4) + ']');
});
