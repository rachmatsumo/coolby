#!/bin/sh
# Membuat deskbuddy_<versi>_all.deb  (jalankan dari folder proyek: sh build_deb.sh)
set -e
cd "$(dirname "$0")"
VER=$(sed -n 's/__version__ = "\(.*\)"/\1/p' __init__.py)
ROOT=build/deskbuddy_${VER}_all
rm -rf build && mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/lib/deskbuddy" "$ROOT/usr/bin" \
  "$ROOT/usr/share/applications" "$ROOT/usr/share/icons/hicolor/scalable/apps" \
  "$ROOT/etc/xdg/autostart"

# Salin isi paket secara utuh (dereference symlink)
cp -rL deskbuddy "$ROOT/usr/lib/deskbuddy/"
find "$ROOT" -name __pycache__ -type d -prune -exec rm -rf {} +

cat > "$ROOT/usr/bin/deskbuddy" <<'EOS'
#!/bin/sh
export PYTHONDONTWRITEBYTECODE=1
cd /usr/lib/deskbuddy
exec /usr/bin/python3 -m deskbuddy "$@"
EOS
chmod 755 "$ROOT/usr/bin/deskbuddy"

cp deskbuddy.desktop "$ROOT/usr/share/applications/"
cp deskbuddy.desktop "$ROOT/etc/xdg/autostart/"
cp deskbuddy.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/"

cat > "$ROOT/DEBIAN/control" <<EOC
Package: deskbuddy
Version: $VER
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, gir1.2-dbusmenu-glib-0.4, librsvg2-common
Recommends: python3-psutil
Maintainer: Coolby <noreply@example.com>
Description: Coolby desktop companion & widget overlay (system tray)
 Widget overlay transparan independen untuk Ubuntu (System Monitor, Pomodoro,
 Cuaca real-time, Musik MPRIS, Kalender collapsible, Jurnal, Sticky Notes),
 Quick App Launcher (Ctrl+Shift+Q), dan robot interaktif coolby.
EOC

dpkg-deb --root-owner-group --build "$ROOT" "build/deskbuddy_${VER}_all.deb"
echo "Selesai: build/deskbuddy_${VER}_all.deb"
