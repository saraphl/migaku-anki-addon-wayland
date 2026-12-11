from anki.buildinfo import version
from aqt.qt import *
from .util import show_msg_box
from . import config
from enum import Enum
import re

# This can be used when older versions continue to be supported
recommended_version_lower_tuple = (2, 1, 49)
# Current recommended version
recommended_version_tuple = (2, 1, 65)

recommended_version = ".".join(str(x) for x in recommended_version_tuple)
recommended_version_lower = ".".join(str(x) for x in recommended_version_lower_tuple)

# Current recommended version using Anki's year.month.patch versioning scheme; the patch is not checked
new_recommended_version_tuple = (26, 11)
new_recommended_version = f"{new_recommended_version_tuple[0]}.{new_recommended_version_tuple[1]:02d}"


class VersionState(Enum):
    OK = 0
    LOWER = 1
    HIGHER = 2
    UNKNOWN = 3


def parse_version():
    # Leading digits of each part, so a pre-release such as 26.11rc1 reads as 26.11; None if unparseable
    parts = [re.match(r"\d+", part) for part in version.split(".")]
    if len(parts) < 2 or not all(parts):
        return None
    return tuple(int(part.group()) for part in parts)


def ignore_key() -> str:
    # Dismissals cover every patch release of a year.month version, like the check itself
    version_tuple = parse_version()
    if version_tuple is None or version_tuple[0] <= 2:
        return version
    return f"{version_tuple[0]}.{version_tuple[1]:02d}"


def get_state() -> VersionState:
    version_tuple = parse_version()
    if version_tuple is None:
        return VersionState.UNKNOWN

    if version_tuple[0] <= 2:
        # Old versioning scheme
        # Major, minor, patch are all breaking
        if version_tuple < recommended_version_lower_tuple:
            return VersionState.LOWER

        if version_tuple > recommended_version_tuple:
            return VersionState.HIGHER
    else:
        # New versioning scheme: any patch release of the recommended year.month is OK
        new_version_tuple = version_tuple[:2]

        if new_version_tuple < new_recommended_version_tuple:
            return VersionState.LOWER

        if new_version_tuple > new_recommended_version_tuple:
            return VersionState.HIGHER

    return VersionState.OK


def check_anki_version_dialog():
    ignore_version_check = config.get("ignore_version_check", {})
    if version in ignore_version_check or ignore_key() in ignore_version_check:
        return

    state = get_state()

    if state == VersionState.OK:
        return

    result = QMessageBox.StandardButton.No

    if state == VersionState.UNKNOWN:
        result = show_msg_box(
            "Could not determine your Anki version. The Migaku addon may not work correctly.\n\n"
            + f"Version {new_recommended_version} is recommended.\n\n"
            + "Do you want to hide this message in the future?",
            buttons=(QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes),
        )

    elif state == VersionState.LOWER:
        result = show_msg_box(
            f"Your Anki version {version} is older than the currently recommended version for the Migaku addons ({new_recommended_version}).\n\n"
            + "The Migaku addon may not work correctly.\n\n"
            + "Do you want to hide this message in the future for this Anki version?",
            buttons=(QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes),
        )

    elif state == VersionState.HIGHER:
        result = show_msg_box(
            f"Your Anki version {version} is newer than the currently recommended version for the Migaku addons ({new_recommended_version}).\n\n"
            + "The Migaku addon may not work correctly.\n\n"
            + "Do you want to hide this message in the future for this Anki version?",
            buttons=(QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes),
        )

    if result == QMessageBox.StandardButton.Yes:
        ignore_version_check[ignore_key()] = True
        config.set("ignore_version_check", ignore_version_check, True)
