# the films open in the window (bugs/editor/20): each with its bible and
# annotations, kept by its root's real path. a tab belongs to the film whose
# script it holds, so switching tabs switches the film, and a save looks up
# its own film rather than the current tab's. no wx.

import os

import trelby.annotations as annotations
import trelby.bible as bible


class OpenFilm:
    # ask(what, conflicts) -> "mine" or "theirs", given to the bible and the
    # annotations for two saves of one record (writer-storage/6)
    def __init__(self, f, ask=None):
        self.film = f
        self.ask = ask
        self.reload()

    # read the bible and the annotations again (after the relink dialog)
    def reload(self):
        self.bible = bible.Bible(self.film)
        self.annotations = annotations.Annotations(self.film)
        self.bible.ask = self.annotations.ask = self.ask

    # what another program saved since the last look (writer-storage/6):
    # (bible ids changed, annotation ids changed), both empty when the
    # database did not change
    def refresh(self):
        db = self.film.db

        if db is None or not db.changed():
            return set(), set()

        return self.bible.refresh(), self.annotations.refresh()


def key(path):
    return os.path.realpath(str(path))


class OpenFilms:
    def __init__(self, ask=None):
        # key(root) -> OpenFilm
        self.films = {}

        # given to every film opened (OpenFilm)
        self.ask = ask

    # open f, replacing a film already open from the same root (its
    # database is closed)
    def add(self, f):
        old = self.films.get(key(f.root))

        if old is not None and old.film is not f:
            old.film.close()

        of = OpenFilm(f, self.ask)
        self.films[key(f.root)] = of

        return of

    # the open film at root, or None
    def at(self, root):
        return self.films.get(key(root))

    # the open film whose script is fileName, or None
    def withScript(self, fileName):
        if not fileName:
            return None

        k = key(fileName)

        for of in self.films.values():
            if key(of.film.partPath("script")) == k:
                return of

        return None
