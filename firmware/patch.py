import re,cairocffi as c,numpy as np
from PIL import Image
def sub(p,*rs):
    s=open(p).read()
    for a,b in rs:
        assert s.count(a)==1,(p,s.count(a),a[:90]);s=s.replace(a,b)
    open(p,'w').write(s)
# icons
def icon(name,f):
    S=c.ImageSurface(c.FORMAT_A8,256,256);g=c.Context(S);g.scale(8,8);g.set_line_width(2.4);g.set_line_join(c.LINE_JOIN_ROUND);g.set_line_cap(c.LINE_CAP_ROUND);f(g);g.stroke()
    im=Image.fromarray(255-np.frombuffer(bytes(S.get_data()),np.uint8).reshape(256,-1)[:,:256]).resize((32,32),Image.BOX).rotate(90,expand=True)
    b=np.packbits(np.asarray(im)>=128,axis=1).tobytes();h=[f'0x{v:02X}' for v in b]
    return f'// size: 32x32\nstatic const uint8_t {name}[] = {{\n'+'\n'.join('    '+', '.join(h[i:i+16])+',' for i in range(0,128,16))+'\n};\n'
def mp(g):
    g.move_to(4,8);g.line_to(12,5);g.line_to(20,8);g.line_to(28,5);g.line_to(28,24);g.line_to(20,27);g.line_to(12,24);g.line_to(4,27);g.close_path()
    g.move_to(12,5);g.line_to(12,24);g.move_to(20,8);g.line_to(20,27)
def bld(g):
    g.rectangle(6,9,12,19);g.move_to(18,15);g.line_to(26,15);g.line_to(26,28);g.line_to(18,28);g.move_to(3,28);g.line_to(29,28)
    for y in(14,19):g.move_to(10,y);g.line_to(14,y)
    g.move_to(22,20);g.line_to(22,20.1);g.move_to(12,28);g.line_to(12,24);g.move_to(9,5);g.line_to(15,5);g.move_to(12,5);g.line_to(12,9)
open('src/components/icons/maps.h','w').write('#pragma once\n#include <cstdint>\n\n'+icon('MapsIcon',mp)+'\n'+icon('BuildingsIcon',bld))
# home
H='src/activities/home/HomeActivity'
sub('src/activities/ActivityManager.h',('NONE, FILE_BROWSER, LIBRARY,','NONE, MAPS, BUILDINGS, FILE_BROWSER, LIBRARY,'),('  void goToPlugins();\n','  void goToPlugins();\n  void goToMaps(bool buildings);\n'))
sub(H+'.h',("""    int i = 0;
    if (item == HomeMenuItem::FILE_BROWSER) return i;""","""    int i = 0;
    if (item == HomeMenuItem::MAPS) return i;
    ++i;
    if (item == HomeMenuItem::BUILDINGS) return i;
    ++i;
    if (item == HomeMenuItem::FILE_BROWSER) return i;"""),("""    if (idx == i++) return HomeMenuItem::FILE_BROWSER;""","""    if (idx == i++) return HomeMenuItem::MAPS;
    if (idx == i++) return HomeMenuItem::BUILDINGS;
    if (idx == i++) return HomeMenuItem::FILE_BROWSER;"""))
sub(H+'.cpp',('int count = 4;  // File Browser, Library, File transfer, Settings','int count = 6;  // Maps, Building a Day, File Browser, Library, File transfer, Settings'),
("""      case HomeMenuItem::FILE_BROWSER:
        onFileBrowserOpen();""","""      case HomeMenuItem::MAPS:
        activityManager.goToMaps(false);
        break;
      case HomeMenuItem::BUILDINGS:
        activityManager.goToMaps(true);
        break;
      case HomeMenuItem::FILE_BROWSER:
        onFileBrowserOpen();"""),
("""{tr(STR_BROWSE_FILES), tr(STR_LIBRARY), tr(STR_FILE_TRANSFER),
                                        tr(STR_SETTINGS_TITLE)};""","""{"Maps", "Building a Day", tr(STR_BROWSE_FILES), tr(STR_LIBRARY),
                                        tr(STR_FILE_TRANSFER), tr(STR_SETTINGS_TITLE)};"""),
('{Folder, Library, Transfer, Settings};','{Maps, Buildings, Folder, Library, Transfer, Settings};'),
('menuItems.insert(menuItems.begin() + 2,','menuItems.insert(menuItems.begin() + 4,'),('menuIcons.insert(menuIcons.begin() + 2,','menuIcons.insert(menuIcons.begin() + 4,'),
("""           pageHeight - (metrics.headerHeight + metrics.homeTopPadding + metrics.verticalSpacing +
                         metrics.homeMenuTopOffset + metrics.buttonHintsHeight)},""","""           // The room that is really left under the cover: the themes fit their rows into it.
           pageHeight - (metrics.homeTopPadding + metrics.homeCoverTileHeight + metrics.homeMenuTopOffset +
                         metrics.buttonHintsHeight + 4)},"""))
sub('src/activities/ActivityManager.cpp',('#include "library/LibraryListActivity.h"\n','#include "library/LibraryListActivity.h"\n#include "maps/MapsActivity.h"\n'),
("""    if (activityName == "FileBrowser") {""","""    if (activityName == "Maps") {
      initialMenuItem = HomeMenuItem::MAPS;
    } else if (activityName == "Buildings") {
      initialMenuItem = HomeMenuItem::BUILDINGS;
    } else if (activityName == "FileBrowser") {"""),
("void ActivityManager::goToPlugins() {","""void ActivityManager::goToMaps(const bool buildings) {
  auto activity =
      makeUniqueNoThrow<MapsActivity>(renderer, mappedInput, buildings ? kmaps::Mode::Buildings : kmaps::Mode::Topo);
  if (!activity) {
    LOG_ERR("ACT", "OOM: maps activity");
    return;
  }
  replaceActivity(std::move(activity));
}

void ActivityManager::goToPlugins() {"""))
# themes: rows close up when seven of them have to fit
sub('src/components/themes/BaseTheme.h',('enum UIIcon {\n  None = 0,\n','enum UIIcon {\n  None = 0,\n  Maps,\n  Buildings,\n'))
L='src/components/themes/lyra/LyraTheme.cpp'
s=open(L).read();a=s.index('void LyraTheme::drawButtonMenu');b=s.index('\n}\n',a);f=s[a:b]
f=f.replace(") const {\n",""") const {
  const int step = std::min(LyraMetrics::values.menuRowHeight + LyraMetrics::values.menuSpacing,
                            std::max(40, rect.height / std::max(1, buttonCount)));
  const int rowHeight = step - (step > 64 ? LyraMetrics::values.menuSpacing : 4);
""",1).replace('rect.y + i * (LyraMetrics::values.menuRowHeight + LyraMetrics::values.menuSpacing), tileWidth,\n                         LyraMetrics::values.menuRowHeight};','rect.y + i * step, tileWidth, rowHeight};').replace('(LyraMetrics::values.menuRowHeight - lineHeight) / 2','(rowHeight - lineHeight) / 2')
assert 'i * step' in f and '(rowHeight - lineHeight)' in f
s=s[:a]+f+s[b:]
s=s.replace("    case UIIcon::Folder:\n      return FolderIcon;","    case UIIcon::Maps:\n      return MapsIcon;\n    case UIIcon::Buildings:\n      return BuildingsIcon;\n    case UIIcon::Folder:\n      return FolderIcon;",1)
s=re.sub(r'(#include "components/icons/library\.h"\n)',r'\1#include "components/icons/maps.h"\n',s,1);assert 'icons/maps.h' in s
open(L,'w').write(s)
B='src/components/themes/BaseTheme.cpp'
s=open(B).read();a=s.index('void BaseTheme::drawButtonMenu');b=s.index('\n}\n',a);f=s[a:b]
f=f.replace(") const {\n",""") const {
  const int step = std::min(BaseMetrics::values.menuRowHeight + BaseMetrics::values.menuSpacing,
                            std::max(30, (rect.height - BaseMetrics::values.verticalSpacing) / std::max(1, buttonCount)));
  const int rowHeight = step - (step > 46 ? BaseMetrics::values.menuSpacing : 5);
""",1).replace('static_cast<int>(i) * (BaseMetrics::values.menuRowHeight + BaseMetrics::values.menuSpacing)','i * step').replace('BaseMetrics::values.menuRowHeight);','rowHeight);').replace('(BaseMetrics::values.menuRowHeight - lineHeight)','(rowHeight - lineHeight)')
s=s[:a]+f+s[b:];open(B,'w').write(s)
# cover grid home
sub('src/components/CoverGridHomeUi.h',('std::array<freeink::ui::TabItem, 5> tabItems;','std::array<freeink::ui::TabItem, 7> tabItems;'))
sub('src/components/CoverGridHomeUi.cpp',('ICONS[] = {FolderIcon, LibraryIcon, BlocksIcon, TransferIcon, Settings2Icon};\n  int count = 0;\n  for (int i = 0; i < 5; ++i) {\n    if (i == 2 &&','ICONS[] = {MapsIcon,   BuildingsIcon, FolderIcon,   LibraryIcon,\n                                             BlocksIcon, TransferIcon,  Settings2Icon};\n  int count = 0;\n  for (int i = 0; i < 7; ++i) {\n    if (i == 4 &&'),
('self.slotTab == SlotTab::NONE && index >= 2 ?','self.slotTab == SlotTab::NONE && index >= 4 ?'),('icon == 2 && self.slotTab == SlotTab::OPDS','icon == 4 && self.slotTab == SlotTab::OPDS'),
('#include "icons/library.h"\n','#include "icons/library.h"\n#include "icons/maps.h"\n'))
# library: the map sheets and the past buildings stay out of the list of books
sub('lib/LibraryIndex/LibraryBuilder.cpp',('{"fonts", "dictionaries", "plugins", "sleep", "sleep-overlay"};','{"fonts", "dictionaries", "plugins", "sleep", "sleep-overlay", "maps"};'),
("    if (equalsLowerAscii(name, root)) return true;\n  }\n","    if (equalsLowerAscii(name, root)) return true;\n  }\n  if (name.substr(0, 6) == \"Topo50\") return true;  // map sheets, opened from Maps\n"))
# main: back to an open map after sleep; the daily book on the way into sleep
sub('src/main.cpp',("  } else if (APP_STATE.openEpubPath.empty() || !APP_STATE.lastSleepFromReader ||","  } else if (kmaps::Mode mapMode; MapsActivity::takeResume(mapMode)) {\n    activityManager.goToMaps(mapMode == kmaps::Mode::Buildings);\n  } else if (APP_STATE.openEpubPath.empty() || !APP_STATE.lastSleepFromReader ||"),
("  syncBookOnSleep(bluetoothStopped);\n","  syncBookOnSleep(bluetoothStopped);\n  // Building a Day: a new book at most every six hours, fetched behind the sleep screen.\n  if (bluetoothStopped && dailybooks::due() && joinWifiForSleep(false)) dailybooks::sync();\n"))
s=open('src/main.cpp').read();i=s.index('#include "activities/');s=s[:i]+'#include "activities/maps/MapsActivity.h"\n'+s[i:];open('src/main.cpp','w').write(s)
s=open('src/activities/maps/MapsActivity.cpp').read();s=s.replace("const bool clean = updates <= 0 || lastGrey != canvas.grey;","const bool clean = updates <= 0;").replace("  lastGrey = canvas.grey;\n","");open('src/activities/maps/MapsActivity.cpp','w').write(s)
s=open('src/activities/maps/MapsActivity.h').read();s=s.replace("  bool lastGrey = false;\n","");open('src/activities/maps/MapsActivity.h','w').write(s)
s=open('platformio.ini').read();s=s.replace("[env:x4c-gh_release]\nextends = base\n","[env:x4c-gh_release]\nextends = base\n",1);open('platformio.ini','w').write(s)
