from cityjson2jsonfg import convert

def test_to_jsonfg_collection(input_model_5907):
    re = convert.to_jsonfg_collection(input_model_5907)
    assert len(re["features"]) == 887

def test_highest_lod_is_selected_numerically():
    from cjio.cityjson import CityJSON

    data = {
        "type": "CityJSON",
        "version": "1.1",
        "metadata": {
            "referenceSystem": "https://www.opengis.net/def/crs/EPSG/0/28992"
        },
        "CityObjects": {
            "id1": {
                "type": "Building",
                "attributes": {},
                "geometry": [
                    {
                        "type": "MultiSurface",
                        "lod": "2.2",
                        "boundaries": [[[0, 1, 2]]],
                    },
                    {
                        "type": "MultiSurface",
                        "lod": "10.0",
                        "boundaries": [[[0, 1, 3]]],
                    },
                ],
            }
        },
        "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 10]],
    }
    cm = CityJSON(j=data)
    cm.load_from_j(transform=False)

    collection = convert.to_jsonfg_collection(cm)
    place = collection["features"][0]["place"]

    assert place["type"] == "MultiPolygon"
    assert place["coordinates"] == [[[[0, 0, 0], [1, 0, 0], [0, 0, 10], [0, 0, 0]]]]
