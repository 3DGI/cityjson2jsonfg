from cityjson2jsonfg import convert


def test_properties_do_not_alias_input_attributes(input_model_5907):
    # Pick a CityObject that actually has attributes with a nested value if available,
    # otherwise seed one so the test does not depend on the sample data contents.
    coid, co = next(iter(input_model_5907.cityobjects.items()))
    co.attributes["name"] = "original"
    co.attributes["nested"] = {"tags": ["a"]}

    result = convert.to_jsonfg_collection(input_model_5907)
    feature = next(f for f in result["features"] if f["id"] == coid)

    assert feature["properties"] is not co.attributes
    assert feature["properties"]["name"] == "original"
    assert feature["properties"]["nested"] == {"tags": ["a"]}
    # Mutating the converted output must not leak back into the CityJSON model.
    feature["properties"]["name"] = "changed"
    feature["properties"]["nested"]["tags"].append("b")
    assert co.attributes["name"] == "original"
    assert co.attributes["nested"] == {"tags": ["a"]}


def test_every_feature_gets_an_independent_properties_dict(input_model_5907):
    cm = input_model_5907
    shared = {"value": 1}
    for co in cm.cityobjects.values():
        co.attributes = shared

    result = convert.to_jsonfg_collection(cm)
    assert len(result["features"]) == 887
    for feature in result["features"]:
        assert feature["properties"] == {"value": 1}
        # Each feature has its own copy, not the shared dict.
        assert feature["properties"] is not shared
        feature["properties"]["value"] = 2
    assert shared == {"value": 1}
