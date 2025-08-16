import os
from typing import List, Dict, Any, Tuple
from staticmap import StaticMap, Line, CircleMarker


def render_static_map(
    polyline_points: List[Tuple[float, float]],
    stops: List[Dict[str, Any]],
    media_root_path: str,
) -> str:
    # Create static map
    m = StaticMap(800, 600, url_template='https://a.tile.openstreetmap.org/{z}/{x}/{y}.png')

    # Add route line (convert to (lon, lat) as staticmap expects lon-lat)
    line_coords = [(lon, lat) for (lat, lon) in polyline_points]
    m.add_line(Line(line_coords, 'blue', 3))

    # Add stops markers
    for s in stops:
        lat = s["location"]["lat"]
        lon = s["location"]["lon"]
        m.add_marker(CircleMarker((lon, lat), 'red', 10))

    image = m.render(zoom=None, center=None)

    os.makedirs(media_root_path, exist_ok=True)
    file_name = 'route_map.png'
    save_path = os.path.join(media_root_path, file_name)
    image.save(save_path)
    return save_path






