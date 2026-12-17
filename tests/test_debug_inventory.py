from combat.debug_utils import print_inventory


def test_inventory_with_magic_levels(capsys):
    save = {
        "inventory": {
            "Anywhere": {"Potion": 3},
            "Magic": {"LV1": {"Fire": 0, "Cure": "2"}, "LV2": {"Aero": 1}},
        }
    }

    print_inventory(save, show_zero=True, sort_by="qty")
    output = capsys.readouterr().out
    assert output.index("LV1 Fire") < output.index("LV2 Aero") < output.index("LV1 Cure")
    assert "[Magic]" in output
    assert "-- subtotal: 3 (3 kinds)" in output
    assert "Total items (sum of qty): 6" in output
    assert "Total kinds: 4" in output

    print_inventory(save)
    output = capsys.readouterr().out
    assert "LV1 Fire" not in output
    assert "Total kinds: 3" in output
