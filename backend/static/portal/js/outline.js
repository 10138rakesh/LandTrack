// Draws the parcel's GeoJSON polygon as an SVG outline (no external libraries).
(function () {
  var data = document.getElementById("geometry-data");
  var svg = document.getElementById("outline");
  if (!data || !svg) return;
  var ring = JSON.parse(data.textContent).coordinates[0];
  var xs = ring.map(function (p) { return p[0]; }), ys = ring.map(function (p) { return p[1]; });
  var minX = Math.min.apply(null, xs), maxX = Math.max.apply(null, xs);
  var minY = Math.min.apply(null, ys), maxY = Math.max.apply(null, ys);
  var scale = 180 / Math.max(maxX - minX, maxY - minY || 1e-9);
  var pts = ring.map(function (p) {
    return (10 + (p[0] - minX) * scale).toFixed(1) + "," + (190 - (p[1] - minY) * scale).toFixed(1);
  }).join(" ");
  svg.innerHTML = '<polygon points="' + pts + '" fill="#cfe8d5" stroke="#2f6b3f" stroke-width="2"/>';
})();
