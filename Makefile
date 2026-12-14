# SPDX-License-Identifier: GPL-3.0-or-later
# Installs Sleepwatch. Used by debian/rules and build-deb.sh, or directly:
#   sudo make install            (into /usr/local)
#   make install DESTDIR=/tmp/x  PREFIX=/usr   (for packaging)

PREFIX ?= /usr/local
DESTDIR ?=
APP_ID = io.github.GittyGrae74.Sleepwatch

BINDIR = $(DESTDIR)$(PREFIX)/bin
DATADIR = $(DESTDIR)$(PREFIX)/share
UNITDIR = $(DESTDIR)$(PREFIX)/lib/systemd/user

all:
	@true

install:
	install -Dm755 src/sleepwatch $(BINDIR)/sleepwatch
	install -Dm644 data/$(APP_ID).desktop $(DATADIR)/applications/$(APP_ID).desktop
	install -Dm644 data/$(APP_ID).metainfo.xml $(DATADIR)/metainfo/$(APP_ID).metainfo.xml
	install -Dm644 man/sleepwatch.1 $(DATADIR)/man/man1/sleepwatch.1
	install -d $(DATADIR)/sleepwatch/sounds
	install -m644 sounds/*.ogg $(DATADIR)/sleepwatch/sounds/
	install -Dm644 sounds/CREDITS.md $(DATADIR)/doc/sleepwatch/SOUND-CREDITS.md
	sed 's|/usr/bin/sleepwatch|$(PREFIX)/bin/sleepwatch|' data/sleepwatch.service > sleepwatch.service.tmp
	install -Dm644 sleepwatch.service.tmp $(UNITDIR)/sleepwatch.service
	rm -f sleepwatch.service.tmp

uninstall:
	rm -f $(BINDIR)/sleepwatch \
	      $(DATADIR)/applications/$(APP_ID).desktop \
	      $(DATADIR)/metainfo/$(APP_ID).metainfo.xml \
	      $(DATADIR)/man/man1/sleepwatch.1 \
	      $(UNITDIR)/sleepwatch.service
	rm -rf $(DATADIR)/sleepwatch $(DATADIR)/doc/sleepwatch/SOUND-CREDITS.md

sounds:
	python3 tools/make-sounds.py

test:
	python3 -I -m unittest discover -s tests

desktop-check:
	python3 -I tests/desktop_check.py

check:
	python3 -m py_compile src/sleepwatch && rm -rf src/__pycache__
	desktop-file-validate data/$(APP_ID).desktop
	appstreamcli validate --no-net data/$(APP_ID).metainfo.xml

clean:
	rm -rf build dist sleepwatch.service.tmp src/__pycache__

.PHONY: all install uninstall sounds test desktop-check check clean
