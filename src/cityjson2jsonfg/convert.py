"""Converter module (convert.py)
Copyright 2022 3DGI <info@3dgi.nl>

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

   http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
"""

from io import StringIO
import json
from copy import deepcopy

import cjio.models
from pyproj import CRS
from click import echo


def to_jsonfg_str(collection):
    out = StringIO()
    out.write(json.dumps(collection, separators=(',', ':')))
    return out


def to_jsonfg_collection(cm):

    collection = {
        "type": "FeatureCollection",
        "conformsTo": [ "[ogc-json-fg-1-0.2:core]", "[ogc-json-fg-1-0.2:3d]" ],
        "features": [],
        "coordRefSys": None,  # CityJSON:metadata:referenceSystem
    }

    feature_template = {
        "id": None,  # CityObject ID
        "type": "Feature",
        "featureType": None,  # CityObject:type mapped to
        "time": None,  # CityJSON:metadata:referenceDate as {"date": referenceDate}
        "properties": None,  # CityObject:attributes
        "geometry": None,  # CityObject:geometry if it has 2.5D representation
        "place": None,  # CityObject:geometry mapped
    }

    # Convert CityObject --> Feature
    geomdim = set()
    feature_time = cm.j.get("metadata", {}).get("referenceDate", None)
    for coid, co in cm.cityobjects.items():
        feature = deepcopy(feature_template)
        feature["id"] = coid
        feature["featureType"] = co.type
        feature["time"] = {"date": feature_time} if feature_time is not None else None
        feature["properties"] = co.attributes
        convert_boundaries(cm, co, feature, geomdim)
        collection["features"].append(feature)

    # Convert CitJSON --> FeatureCollection
    collection["coordRefSys"] = cm.j.get("metadata", {}).get("referenceSystem", None)
    collection["geometryDimension"] = geomdim.pop() if len(geomdim) == 1 else None

    return collection


def convert_boundaries(cm, co, feature, geomdim):
    """Convert a CityObject's Geometry to the feature geometry/place.

    Updates the `feature` and populates the `"geometry"` and/or `"place"` members as
    appropriate.

    :param cm: An instance of :class:`cjio.cityjson.CityJSON`.
    :param co: An instance of :class:`cjio.models.CityObject`.
    :param feature: A JSON-FG feature to update.
    :type feature: dict
    :param geomdim: An empty set to be updated. Stores the geometry dimensions of
        the citymodel.
    :type geomdim: set
    """
    if not co.geometry:
        return
    max_lod = max(g.lod for g in co.geometry)
    for source_geom in co.geometry:
        # Reprojecting changes the boundaries, so work on a copy to keep the
        # input city model untouched.
        geom = deepcopy(source_geom)
        if geom.lod < "0.2":
            if geom.type == "MultiSurface":
                geometry_type = "MultiPolygon"
                dimension = 2
            elif geom.type == "MultiPoint":
                geometry_type = "MultiPoint"
                dimension = 0
            elif geom.type == "MultiLineString":
                geometry_type = "MultiLineString"
                dimension = 1
            else:
                echo(
                    f"Invalid CityJSON Geometry type {geom.type} for converting to JSON-FG 'geometry', skipping geometry.")
                continue
            crs_to = CRS("OGC:CRS84")
            boundaries_crs84 = geom.reproject(cm.get_epsg(), crs_to=crs_to)
            geom.boundaries = boundaries_crs84
            feature["geometry"] = {
                "type": geometry_type,
                "coordinates": geometry_to_coordinates(geom),
            }
            geomdim.add(dimension)
        # We only convert the highest LoD to "place"
        elif geom.lod == max_lod:
            if geom.type == "Solid":
                place_type = "Polyhedron"
            elif geom.type == "MultiSurface":
                place_type = "MultiPolygon"
            else:
                echo(f"CityJSON Geometry type {geom.type} is not supported for converting to JSON-FG 'place', skipping geometry.")
                continue
            feature["place"] = {
                "type": place_type,
                "coordinates": geometry_to_coordinates(geom),
            }
            geomdim.add(3)


def geometry_to_coordinates(geometry: cjio.models.Geometry) -> list:
    """Convert a CityJSON Geometry to JSON-FG coordinates."""
    if geometry.type == "Solid":
        return [
            [ [ring + [ring[0], ] for ring in surface] for surface in shell ]
            for shell in geometry.boundaries
        ]
    elif geometry.type == "MultiSurface":
        return [
            [ring + [ring[0], ] for ring in surface]
            for surface in geometry.boundaries
        ]
    elif geometry.type == "MultiPoint" or geometry.type == "MultiLineString":
        return geometry.boundaries
