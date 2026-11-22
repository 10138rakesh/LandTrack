"""GeoJSON Polygon validation shared by the model, Django forms and DRF serializers."""
import math

from django.core.exceptions import ValidationError


def _check_position(pos):
    if not isinstance(pos, (list, tuple)) or len(pos) < 2:
        raise ValidationError("Each coordinate must be a [longitude, latitude] pair.")
    lon, lat = pos[0], pos[1]
    for v in (lon, lat):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValidationError("Coordinates must be finite numbers.")
    if not -180 <= lon <= 180:
        raise ValidationError("Longitude must be between -180 and 180.")
    if not -90 <= lat <= 90:
        raise ValidationError("Latitude must be between -90 and 90 (order is [longitude, latitude]).")


def validate_polygon(value):
    """Accept a GeoJSON geometry dict of type Polygon with closed linear rings."""
    if not isinstance(value, dict):
        raise ValidationError("Geometry must be a GeoJSON object.")
    if value.get("type") != "Polygon":
        raise ValidationError('Geometry type must be "Polygon".')
    rings = value.get("coordinates")
    if not isinstance(rings, list) or not rings:
        raise ValidationError("Polygon needs a non-empty 'coordinates' array of rings.")
    for ring in rings:
        if not isinstance(ring, list) or len(ring) < 4:
            raise ValidationError("Each polygon ring needs at least 4 positions (first equals last).")
        for pos in ring:
            _check_position(pos)
        if list(ring[0][:2]) != list(ring[-1][:2]):
            raise ValidationError("Polygon rings must be closed (first and last position must match).")
    return value
