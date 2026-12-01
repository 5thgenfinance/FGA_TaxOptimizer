from app import curves, whatif, whatif_ui


def _left() -> int:
    return whatif_ui.CHART_LEFT - whatif_ui.SLIDER_INSET + whatif_ui.SLIDER_LEFT_SHIFT


def test_the_slider_is_padded_by_the_plot_offsets_less_the_track_inset():
    css = whatif_ui.css()
    right = whatif_ui.CHART_RIGHT - whatif_ui.SLIDER_INSET
    assert f"padding-left: {_left()}px" in css and f"padding-right: {right}px" in css


def test_the_left_end_of_the_slider_is_moved_28_px_right_and_the_lower_curve_is_180_px_tall():
    assert whatif_ui.SLIDER_LEFT_SHIFT == 28
    assert whatif_ui.BOTTOM_HEIGHT == 180 and whatif_ui.TOP_HEIGHT == 150


def test_every_lever_container_and_slider_is_styled():
    css = whatif_ui.css()
    assert all(f".st-key-wi_lever_{lever}" in css for lever in curves.LEVERS)
    assert all(f".st-key-{key}" in css for key in whatif.SLIDER_KEYS.values())


def test_the_label_is_pulled_back_so_only_the_track_moves():
    assert f"margin-left: -{_left()}px" in whatif_ui.css()


def test_the_axis_column_is_wide_enough_to_hold_the_labels():
    assert whatif_ui.CHART_LEFT >= 100 and whatif_ui.CHART_RIGHT > whatif_ui.SLIDER_INSET
