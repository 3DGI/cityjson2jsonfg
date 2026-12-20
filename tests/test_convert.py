from cityjson2jsonfg import convert

def test_to_jsonfg_collection(input_model_5907):
    re = convert.to_jsonfg_collection(input_model_5907)
    assert len(re["features"]) == 887

def test_to_jsonfg_collection_with_geometryless_object(input_model_5907):
    """CityObjects such as parent buildings may have no geometry of their own."""
    from cjio.models import CityObject

    input_model_5907.cityobjects["parent_without_geometry"] = CityObject(
        "parent_without_geometry", type="Building", children=["child"]
    )

    result = convert.to_jsonfg_collection(input_model_5907)

    feature = next(
        f for f in result["features"] if f["id"] == "parent_without_geometry"
    )
    assert feature["geometry"] is None
    assert feature["place"] is None


def test_to_jsonfg_collection_skips_unsupported_geometry(input_model_5907):
    """Unsupported geometry types must not leave partial geometry/place members."""
    from cjio.models import CityObject, Geometry

    input_model_5907.cityobjects["unsupported_2d"] = CityObject(
        "unsupported_2d",
        type="Building",
        geometry=[Geometry(type="CompositeSurface", lod="0", boundaries=[])],
    )
    input_model_5907.cityobjects["unsupported_3d"] = CityObject(
        "unsupported_3d",
        type="Building",
        geometry=[Geometry(type="MultiSolid", lod="2", boundaries=[])],
    )

    result = convert.to_jsonfg_collection(input_model_5907)

    features = {f["id"]: f for f in result["features"]}
    assert features["unsupported_2d"]["geometry"] is None
    assert features["unsupported_2d"]["place"] is None
    assert features["unsupported_3d"]["geometry"] is None
    assert features["unsupported_3d"]["place"] is None


def test_to_jsonfg_collection_does_not_mutate_input_model(input_model_5907):
    from copy import deepcopy

    coid, co = next(
        (coid, co)
        for coid, co in input_model_5907.cityobjects.items()
        if any(g.type == "MultiSurface" and g.lod < "0.2" for g in co.geometry)
    )
    original_boundaries = deepcopy(co.geometry[0].boundaries)

    first = convert.to_jsonfg_collection(input_model_5907)

    assert co.geometry[0].boundaries == original_boundaries

    second = convert.to_jsonfg_collection(input_model_5907)
    first_feature = next(f for f in first["features"] if f["id"] == coid)
    second_feature = next(f for f in second["features"] if f["id"] == coid)
    assert first_feature["geometry"] == second_feature["geometry"]
