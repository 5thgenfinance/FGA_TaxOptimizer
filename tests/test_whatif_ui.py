from app import curves, whatif, whatif_ui


def test_the_slider_is_padded_by_the_plot_offsets_less_the_track_inset():
    css = whatif_ui.css()
    left = whatif_ui.CHART_LEFT - whatif_ui.SLIDER_INSET
    right = whatif_ui.CHART_RIGHT - whatif_ui.SLIDER_INSET
    assert f"padding-left: {left}px" in css and f"padding-right: {right}px" in css


def test_every_lever_container_and_slider_is_styled():
    css = whatif_ui.css()
    assert all(f".st-key-wi_lever_{lever}" in css for lever in curves.LEVERS)
    assert all(f".st-key-{key}" in css for key in whatif.SLIDER_KEYS.values())


def test_the_label_is_pulled_back_so_only_the_track_moves():
    css = whatif_ui.css()
    left = whatif_ui.CHART_LEFT - whatif_ui.SLIDER_INSET
    assert f"margin-left: -{left}px" in css


def test_the_axis_column_is_wide_enough_to_hold_the_labels():
    assert whatif_ui.CHART_LEFT >= 100 and whatif_ui.CHART_RIGHT > whatif_ui.SLIDER_INSET
