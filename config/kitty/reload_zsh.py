"""Ask the active local shell to reload its config only while it is at a prompt."""

from kittens.tui.handler import result_handler


def main(args):
    pass


@result_handler(no_ui=True)
def handle_result(args, answer, target_window_id, boss):
    window = boss.window_id_map.get(target_window_id)
    if window is not None and window.at_prompt and not window.child_is_remote:
        window.write_to_child(b"\x1b[99~")
