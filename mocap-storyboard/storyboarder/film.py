"""Opening a film in the storyboarder (shell/2): the engine reads it
(planos.open_film), after the checks that let the window say, in words, why a
film cannot be opened. Nothing is written."""
import time
from pathlib import Path

from mocap_contracts import film_convert
from mocap_contracts.errors import ContractError, DatabaseBusy, DatabaseTooNew, WrongSystem

import planos
from storyboarder.i18n import _

BUSY_WAIT = 1.0  # seconds before the one more try at a busy database


class Refused(Exception):
    """The film was not opened; the text says why."""


def open_film(root):
    """The engine's Film of root, read from its database; Refused with the reason."""
    root = Path(root)
    if not (root / "film.json").exists():
        raise Refused(_("{root} is not a film: it has no film.json.").format(root=root))
    try:
        stored = film_convert.stored(root)
    except (ContractError, OSError) as e:
        raise Refused(_("The film.json of {root} cannot be read: {error}").format(root=root, error=e)) from None
    if stored != "database":
        raise Refused(_("{root} keeps its records in files, from an older writer: convert it first "
                        "(python -m mocap_contracts.film_convert \"{root}\" --do).").format(root=root))
    if planos.windows_drive_in_wsl(root):
        raise Refused(_("{root} is on a Windows disk: open it in the storyboarder on Windows, not in WSL.").format(root=root))
    for attempt in (1, 2):
        try:
            film = planos.open_film(root)
            break
        except DatabaseBusy:
            if attempt == 2:
                raise Refused(_("The database of {root} is busy: another program is saving. Try again in a moment.").format(root=root)) from None
            time.sleep(BUSY_WAIT)
        except DatabaseTooNew:
            raise Refused(_("{root} was saved by a newer version: update the storyboarder.").format(root=root)) from None
        except WrongSystem:
            raise Refused(_("{root} is on a Windows disk: open it in the storyboarder on Windows, not in WSL.").format(root=root)) from None
        except (ContractError, OSError) as e:
            raise Refused(_("{root} cannot be read: {error}").format(root=root, error=e)) from None
    if not film.database:
        raise Refused(_("The database of {root} has no script yet: open the film in the writer and save it.").format(root=root))
    return film
