/**
 * lakeGeometry.js
 *
 * Converts the Bellandur Lake OSM boundary (WGS84 MultiPolygon) into a
 * local flat coordinate system suitable for Three.js rendering.
 *
 * Coordinate system
 * -----------------
 * Origin  : centroid of the bounding box of the entire MultiPolygon
 * Units   : metres (1 degree latitude ≈ 111,320 m; longitude scaled by cos(lat))
 * Axes    : X = east, Y = north  (Z is used for elevation by the caller)
 *
 * Also handles reprojection of UTM Zone 43N (EPSG:32643) candidate-change
 * polygons into the same local coordinate system.
 */

// ─── Geodetic helpers ─────────────────────────────────────────────────────────

const DEG_TO_RAD = Math.PI / 180;
const METRES_PER_DEG_LAT = 111320; // close enough for a ~15 km lake

/**
 * Convert WGS84 [lng, lat] to local metres [x, y] given an origin [lng0, lat0].
 */
export function wgs84ToLocal([lng, lat], [lng0, lat0]) {
  const cosLat = Math.cos(lat0 * DEG_TO_RAD);
  const x = (lng - lng0) * METRES_PER_DEG_LAT * cosLat;
  const y = (lat - lat0) * METRES_PER_DEG_LAT;
  return [x, y];
}

/**
 * Inverse Transverse Mercator for UTM Zone 43N (EPSG:32643).
 * Returns [lng, lat] in WGS84 degrees.
 * Accurate to < 1 m anywhere near Bellandur.
 */
export function utmToWgs84(easting, northing) {
  const k0 = 0.9996;
  const a  = 6378137.0;
  const f  = 1 / 298.257223563;
  const e2 = 2 * f - f * f;
  const e4 = e2 * e2;
  const e6 = e4 * e2;
  const e1 = (1 - Math.sqrt(1 - e2)) / (1 + Math.sqrt(1 - e2));

  const lon0 = 75 * DEG_TO_RAD;
  const x = easting - 500000;
  const y = northing;

  const M  = y / k0;
  const mu = M / (a * (1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256));

  const phi1 = mu
    + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * Math.sin(2 * mu)
    + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * Math.sin(4 * mu)
    + (151 * e1 ** 3 / 96) * Math.sin(6 * mu)
    + (1097 * e1 ** 4 / 512) * Math.sin(8 * mu);

  const N1 = a / Math.sqrt(1 - e2 * Math.sin(phi1) ** 2);
  const T1 = Math.tan(phi1) ** 2;
  const C1 = (e2 / (1 - e2)) * Math.cos(phi1) ** 2;
  const R1 = a * (1 - e2) / (1 - e2 * Math.sin(phi1) ** 2) ** 1.5;
  const D  = x / (N1 * k0);

  const lat = phi1
    - (N1 * Math.tan(phi1) / R1) * (
        D ** 2 / 2
      - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * e2 / (1 - e2)) * D ** 4 / 24
      + (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * e2 / (1 - e2) - 3 * C1 ** 2) * D ** 6 / 720
    );

  const lon = lon0 + (
      D
    - (1 + 2 * T1 + C1) * D ** 3 / 6
    + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * e2 / (1 - e2) + 24 * T1 ** 2) * D ** 5 / 120
  ) / Math.cos(phi1);

  return [lon / DEG_TO_RAD, lat / DEG_TO_RAD]; // [lng, lat]
}

// ─── Bounding box / centroid ──────────────────────────────────────────────────

function ringBounds(ring) {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const [x, y] of ring) {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  return { minX, maxX, minY, maxY };
}

/**
 * Compute [lngCenter, latCenter] centroid of a WGS84 MultiPolygon.
 */
export function multiPolygonCentroid(multiPolygonCoords) {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const polygon of multiPolygonCoords) {
    for (const ring of polygon) {
      const b = ringBounds(ring);
      if (b.minX < minX) minX = b.minX;
      if (b.maxX > maxX) maxX = b.maxX;
      if (b.minY < minY) minY = b.minY;
      if (b.maxY > maxY) maxY = b.maxY;
    }
  }
  return [(minX + maxX) / 2, (minY + maxY) / 2];
}

/**
 * Returns the bounding box of all local-coord rings, in metres.
 */
export function localBounds(polygonsLocal) {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const polygon of polygonsLocal) {
    for (const ring of polygon) {
      for (const [x, y] of ring) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
  }
  return { minX, maxX, minY, maxY, width: maxX - minX, height: maxY - minY };
}

// ─── Main geometry builder ────────────────────────────────────────────────────

/**
 * Parse the lake boundary GeoJSON FeatureCollection and return everything
 * the renderer needs.
 *
 * @param {object} geojson  Parsed bellandur_lake_osm_candidate.geojson
 * @returns {{
 *   origin: [number, number],          // [lng0, lat0] WGS84
 *   polygons: [number, number][][][],   // local-coord polygons (outer + holes)
 *   bounds: object,                     // { minX, maxX, minY, maxY, width, height }
 *   scale: number,                      // metres ÷ Three.js scene unit (always 1 here)
 * }}
 */
export function parseLakeBoundary(geojson) {
  // Collect the MultiPolygon coordinates (the boundary is one Feature)
  const feature = geojson.features[0];
  const geom = feature.geometry;

  // Accept both MultiPolygon and Polygon
  const rawPolygons =
    geom.type === 'MultiPolygon'
      ? geom.coordinates
      : [geom.coordinates];

  // Compute origin from WGS84 coordinates
  const origin = multiPolygonCentroid(rawPolygons);

  // Convert every ring to local metres
  const polygons = rawPolygons.map(polygon =>
    polygon.map(ring =>
      ring.map(coord => wgs84ToLocal(coord, origin))
    )
  );

  const bounds = localBounds(polygons);

  return { origin, polygons, bounds };
}

/**
 * Convert UTM-43N candidate change polygons to the same local coordinate system.
 *
 * @param {object} geojson   Parsed buffer_change_polygons.geojson
 * @param {[number,number]}  origin  [lng0, lat0] from parseLakeBoundary
 * @returns {Array<{ props: object, localRings: [number,number][][] }>}
 */
export function parseCandidates(geojson, origin) {
  return geojson.features.map((f, idx) => {
    const coords = f.geometry.coordinates;  // rings in UTM 43N
    const localRings = coords.map(ring =>
      ring.map(([e, n]) => {
        const [lng, lat] = utmToWgs84(e, n);
        return wgs84ToLocal([lng, lat], origin);
      })
    );
    return {
      id: idx,
      props: f.properties,
      localRings,
    };
  });
}

// ─── Three.js Shape / ExtrudeGeometry builder ─────────────────────────────────

/**
 * Build a Three.js Shape from the outer ring of a local-coord polygon.
 * Holes are added as Shape.holes.
 *
 * We import THREE lazily to avoid bundling it into this utility module at
 * import time — the caller (Lake3D.jsx) controls when Three loads.
 */
export function buildThreeShape(THREE, polygon) {
  // polygon[0] = outer ring, polygon[1..] = holes
  const outer = polygon[0];
  const shape = new THREE.Shape();

  shape.moveTo(outer[0][0], outer[0][1]);
  for (let i = 1; i < outer.length; i++) {
    shape.lineTo(outer[i][0], outer[i][1]);
  }
  shape.closePath();

  // Add holes
  for (let h = 1; h < polygon.length; h++) {
    const hole = new THREE.Path();
    hole.moveTo(polygon[h][0][0], polygon[h][0][1]);
    for (let i = 1; i < polygon[h].length; i++) {
      hole.lineTo(polygon[h][i][0], polygon[h][i][1]);
    }
    hole.closePath();
    shape.holes.push(hole);
  }

  return shape;
}

/**
 * Build a flat Three.js Shape for a candidate polygon (outer ring only).
 */
export function buildCandidateShape(THREE, localRings) {
  const outer = localRings[0];
  const shape = new THREE.Shape();
  shape.moveTo(outer[0][0], outer[0][1]);
  for (let i = 1; i < outer.length; i++) {
    shape.lineTo(outer[i][0], outer[i][1]);
  }
  shape.closePath();
  return shape;
}
