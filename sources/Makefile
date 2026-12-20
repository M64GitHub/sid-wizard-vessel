# $Id: Makefile 382 2014-06-23 17:53:01Z hermitsoft $
# SID-Wizard-Vessel Live (m64): 1SID only, the 2SID/3SID editors no longer fit next to the sync code.
# Tools: 64tass, c1541 (VICE) and exomizer 2.0.7..2.0.9 (see ../docs/building.md): the splash wrapper
# restores an LDY# opcode at $080D, which only matches the 2.0.x decruncher; 3.x builds a .prg that crashes.
AS=64tass
AFLAGS=-C -a
PACKER=exomizer
CBMDISK=c1541
X64=x64
XFLAGS= -autostartprgmode 1 +cart
 #-autostartprgmode 1 -autostart-warp
SOURCEDIR=.
BINARYDIR=../application
EXASWMDIR=../examples
EXASWIDIR=$(EXASWMDIR)/instruments
DOCDIR=../manuals
APPNAME1=SID-Wizard-Vessel
APPVERSION=1.8
APPNAME2=SID-Maker
APPNAME3=SW-$(APPVERSION)-UserManual
DOCNAME1=$(APPNAME1)-$(APPVERSION)-UserManual.txt
KUSS= > /dev/null
EXOMIZER_VERSION:=$(shell $(PACKER) -v 2>&1 | sed -n 's/.*Exomizer v\([0-9.]*\).*/\1/p' | head -1)

SW-SOURCES=settings.cfg SWM-spec.src include/irq.inc include/startupmenu.inc include/altplayers.inc
SW-SOURCES+=include/displayer1.inc include/player.asm include/playadapter.inc
SW-SOURCES+=include/menu.inc include/packdepack.inc include/commonsubs.inc
SW-SOURCES+=graphics/graphics.inc include/displayer2.inc
SW-SOURCES+=include/keyhandler.inc include/datawriter.inc include/insdelcopy.inc
SW-SOURCES+=graphics/sw-charset.prg graphics/sw-header.prg
SW-SOURCES+=include/midisubs.inc include/vessel/vesselsubs.inc include/vessel/vesselsubmenu.inc include/vessel/vesselnmi.inc MIDI-C64.asm HerMIDI/HerMIDI-C64.asm
SM-SOURCES=settings.cfg SWM-spec.src include/player.asm include/packdepack.inc
SM-SOURCES+=include/keyhandler.inc include/menu.inc include/altplayers.inc
UM-SOURCES=../manuals/SID-Wizard-$(APPVERSION)-UserManual.txt $(EXASWMDIR)/sid-exports/flashitback.sid
SWS-SOURCES=graphics/sw-splash-vessel.prg
SNG-SOURCES=sng2swm/sng2swm.cpp sng2swm/sng.h sng2swm/swm.h
SW-SOURCE=editor.asm
SM-SOURCE=exporter.asm
UM-SOURCE=usermanual.asm
SWS-SOURCE=$(APPNAME1)-splashed.asm

SW-SPLASH=$(APPNAME1)-$(APPVERSION).prg
SW-SPLASH-KERNAL=$(APPNAME1)-$(APPVERSION)-KERNALload.prg
SW-EXEC=$(APPNAME1)-nopack.prg
SW-EXEC-KERNAL=$(APPNAME1)-nopack-KERNAL.prg
SM-EXEC=$(APPNAME2)-nopack.prg
SM-EXEC-KERNAL=$(APPNAME2)-nopack-KERNAL.prg
UM-EXEC=$(APPNAME3)-nopack.prg
SW-PACK=$(APPNAME1)-packed.prg
SW-PACK-KERNAL=$(APPNAME1)-packed-KERNAL.prg
SM-PACK=$(APPNAME2)-$(APPVERSION).prg
SM-PACK-KERNAL=$(APPNAME2)-$(APPVERSION)-KERNALload.prg
UM-PACK=$(APPNAME3).prg
SM-SFX-EXEC=$(APPNAME2)-SFX-nopack.prg
SM-SFX-PACK=$(APPNAME2)-SFX.prg
SM-SWP-EXEC=$(APPNAME2)-SWP-nopack.prg
SM-SWP-PACK=$(APPNAME2)-SWP.prg
SM-SWP-FX-EXEC=$(APPNAME2)-SWP-FX-nopack.prg
SM-SWP-FX-PACK=$(APPNAME2)-SWP-FX.prg
SWM-CONVERTER=SWMconvert
SNG-CONVERTER=sng2swm

CP?=cp -f
MD=mkdir
ICON=SID-Wizard.png
MENUENTRY=SID-Wizard.desktop
CC=gcc
CPPC=g++
APPDIR=/usr/local/bin
#APPDIR2=/usr/local/apps/$(APPNAME1)
APPDIR3=/opt/$(APPNAME1)
ICONDIR=/usr/share/icons
DESKDIR=/usr/share/applications
SW-ICON=SW-icon-32x32.png

all: $(BINARYDIR)/$(SW-SPLASH) $(BINARYDIR)/$(SW-SPLASH-KERNAL) $(BINARYDIR)/$(SM-PACK) $(BINARYDIR)/$(SM-PACK-KERNAL) $(BINARYDIR)/$(SM-SFX-PACK) $(BINARYDIR)/$(SM-SWP-PACK) $(BINARYDIR)/$(SM-SWP-FX-PACK) \
      $(BINARYDIR)/$(UM-PACK) $(BINARYDIR)/$(SWM-CONVERTER) $(BINARYDIR)/$(SNG-CONVERTER) \
      Conversion-Examples $(BINARYDIR)/$(APPNAME1)-$(APPVERSION)-disk1.d64 $(BINARYDIR)/$(APPNAME1)-$(APPVERSION)-disk2.d64 $(BINARYDIR)/$(APPNAME1)-instruments.d64
.PHONY: all clean install editor exporter toolcheck
.INTERMEDIATE: $(BINARYDIR)/$(SW-PACK) $(BINARYDIR)/$(SW-EXEC) $(BINARYDIR)/$(SW-PACK-KERNAL) $(BINARYDIR)/$(SW-EXEC-KERNAL) \
                $(BINARYDIR)/$(SM-EXEC) $(BINARYDIR)/$(SM-EXEC-KERNAL) $(BINARYDIR)/$(SM-SFX-EXEC) $(BINARYDIR)/$(SM-SWP-EXEC) $(BINARYDIR)/$(SM-SWP-FX-EXEC) $(BINARYDIR)/$(UM-EXEC)
.INTERMEDIATE: editor.prg exporter.prg

upload: $(BINARYDIR)/$(APPNAME1)-$(APPVERSION).prg
	ncftpput -p "" -Cv c64 $(BINARYDIR)/$(APPNAME1)-$(APPVERSION).prg /Temp/$(APPNAME1)-$(APPVERSION).prg

toolcheck:
	@case "$(EXOMIZER_VERSION)" in 2.0.[7-9]) ;; *) echo "exomizer '$(EXOMIZER_VERSION)' found, need 2.0.7..2.0.9 (3.x breaks the splash; see ../docs/building.md)"; exit 1;; esac

#header sprites (logo band in the top border): painted as a PNG, 168x21, see ../tools/gfx/sprites.py
graphics/sw-header.prg: graphics/sw-header.png ../tools/gfx/sprites.py
	python3 ../tools/gfx/sprites.py build $< $@

#splash picture: painted as a PNG (C64 palette, max. 2 colours per 8x8 cell), converted to hires
graphics/sw-splash-vessel.prg: graphics/splash-vessel-live.png ../tools/gfx/splash.py
	python3 ../tools/gfx/splash.py build $< $@

wizard: $(BINARYDIR)/$(SW-SPLASH)
wizardlabels: $(SW-SOURCE) $(SW-SOURCES)
	$(AS) $(AFLAGS) -l WIZARDLABELS.txt --vice-labels -D SID_AMOUNT=1 -D SWversion="'$(APPVERSION)'" -o tmp.out $<
	$(RM) tmp.out

wizarddump: $(SW-SOURCE) $(SW-SOURCES)
	$(AS) $(AFLAGS) -L WIZARD.asm -D SID_AMOUNT=1 -D SWversion="'$(APPVERSION)'" -o tmp.out $<
	$(RM) tmp.out

#C64 executables
$(BINARYDIR)/$(SW-SPLASH): $(SWS-SOURCE) $(BINARYDIR)/$(SW-PACK) $(SWS-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -o $@ $<
$(BINARYDIR)/$(SW-PACK): $(BINARYDIR)/$(SW-EXEC) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SW-EXEC): $(SW-SOURCE) $(SW-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(SW-SPLASH-KERNAL): $(SWS-SOURCE) $(BINARYDIR)/$(SW-PACK-KERNAL) $(SWS-SOURCES)
	$(AS) $(AFLAGS) -D KERNAL_LOADSAVE=1 -D SID_AMOUNT=1 -o $@ $<
$(BINARYDIR)/$(SW-PACK-KERNAL): $(BINARYDIR)/$(SW-EXEC-KERNAL) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SW-EXEC-KERNAL): $(SW-SOURCE) $(SW-SOURCES)
	$(AS) $(AFLAGS) -D KERNAL_LOADSAVE=1 -D SID_AMOUNT=1 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(SM-PACK): $(BINARYDIR)/$(SM-EXEC) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SM-EXEC): $(SM-SOURCE) $(SM-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SFX_SUPPORT=0 -D SLOWDOWN_SUPP=0 -D SWP_EXPORT=0 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(SM-PACK-KERNAL): $(BINARYDIR)/$(SM-EXEC-KERNAL) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SM-EXEC-KERNAL): $(SM-SOURCE) $(SM-SOURCES)
	$(AS) $(AFLAGS) -D KERNAL_LOADSAVE=1 -D SID_AMOUNT=1 -D SFX_SUPPORT=0 -D SLOWDOWN_SUPP=0 -D SWP_EXPORT=0 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(SM-SFX-PACK): $(BINARYDIR)/$(SM-SFX-EXEC) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SM-SFX-EXEC): $(SM-SOURCE) $(SM-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SFX_SUPPORT=1 -D SLOWDOWN_SUPP=0 -D SWP_EXPORT=0 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(SM-SWP-PACK): $(BINARYDIR)/$(SM-SWP-EXEC) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SM-SWP-EXEC): $(SM-SOURCE) $(SM-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SFX_SUPPORT=0 -D SLOWDOWN_SUPP=0 -D SWP_EXPORT=1 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(SM-SWP-FX-PACK): $(BINARYDIR)/$(SM-SWP-FX-EXEC) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(SM-SWP-FX-EXEC): $(SM-SOURCE) $(SM-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SFX_SUPPORT=1 -D SLOWDOWN_SUPP=1 -D SWP_EXPORT=1 -D SWversion="'$(APPVERSION)'" -o $@ $<

$(BINARYDIR)/$(UM-PACK): $(BINARYDIR)/$(UM-EXEC) | toolcheck
	$(PACKER) sfx sys -q -o $@ $<
$(BINARYDIR)/$(UM-EXEC): $(UM-SOURCE) $(UM-SOURCES)
	$(AS) $(AFLAGS) -o $@ $<

#SWMconvert, sng2swm, conversion examples: errors ignored (32-bit Linux/wine builds of Hermit's tools)
.IGNORE: $(BINARYDIR)/$(SWM-CONVERTER) $(BINARYDIR)/$(SNG-CONVERTER) Conversion-Examples
$(BINARYDIR)/$(SWM-CONVERTER): $(SWM-CONVERTER).c SWM-spec.src
	$(CC) -m32 -w $< -o $@ -lm -s
	wine gcc.exe -m32 -w $< -o "$@.exe" -lm -s

#sng2swm
$(BINARYDIR)/$(SNG-CONVERTER): $(SNG-CONVERTER)/$(SNG-CONVERTER).cpp $(SNG-SOURCES) 
	$(CPPC) $< -m32 -o $@ -lm -s
	wine g++.exe $< -m32 -s -o "$@.exe" -lm -s

#generate XM/MID exports and import example XM/MID/SNG files
Conversion-Examples: $(BINARYDIR)/$(SWM-CONVERTER) $(BINARYDIR)/$(SNG-CONVERTER) $(EXASWMDIR)/
	for inputfile in $(EXASWMDIR)/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(BINARYDIR)/$(SWM-CONVERTER) $$inputfile $(EXASWMDIR)/xm-exports/$${outputfile%.*}.xm $(KUSS) ; done ;
	for inputfile in $(EXASWMDIR)/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(BINARYDIR)/$(SWM-CONVERTER) $$inputfile $(EXASWMDIR)/mid-exports/$${outputfile%.*}.mid $(KUSS) ; done ;
	for inputfile in $(EXASWMDIR)/xm-imports/*.xm ; do $(BINARYDIR)/$(SWM-CONVERTER) $$inputfile $${inputfile%.*}.swm ; done ;
	for inputfile in $(EXASWMDIR)/mid-imports/*.mid ; do $(BINARYDIR)/$(SWM-CONVERTER) $$inputfile $${inputfile%.*}.swm $(KUSS) ; done ;
	for inputfile in $(EXASWMDIR)/sng-imports/*.sng ; do $(BINARYDIR)/$(SNG-CONVERTER) $$inputfile $${inputfile%.*}.swm $(KUSS) ; done ;
	for inputfile in $(EXASWMDIR)/sng-imports/todisk/*.sng ; do $(BINARYDIR)/$(SNG-CONVERTER) $$inputfile $${inputfile%.*}.swm $(KUSS) ; done ;


#SID-Wizard-Vessel disk
$(BINARYDIR)/$(APPNAME1)-$(APPVERSION)-disk1.d64: $(BINARYDIR)/$(SW-SPLASH) $(BINARYDIR)/$(SW-SPLASH-KERNAL) $(BINARYDIR)/$(SM-PACK) $(BINARYDIR)/$(UM-PACK) $(EXASWMDIR)/ $(EXASWMDIR)/sng-imports/todisk $(EXASWMDIR)/swm-more
	$(CBMDISK) -format "sw-vessel live,s1" d64 $@
	$(CBMDISK) -attach $@ -write $(BINARYDIR)/$(SW-SPLASH) sw-vessel-live
	$(CBMDISK) -attach $@ -write $(BINARYDIR)/$(SW-SPLASH-KERNAL) sw-vessel-kernal
	$(CBMDISK) -attach $@ -write $(BINARYDIR)/$(SM-PACK) sid-maker-$(APPVERSION)
	$(CBMDISK) -attach $@ -write $(BINARYDIR)/$(UM-PACK) sw-$(APPVERSION)-manual
	$(CBMDISK) -attach $@ -write ./dummyfile CCCCCCCCCCCCCCCC
	for inputfile in $(EXASWMDIR)/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $@ -write $$inputfile $${outputfile} ; done;
	$(CBMDISK) -attach $@ -write ./dummyfile "CCCsng-importCCC"
	for inputfile in $(EXASWMDIR)/sng-imports/todisk/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $@ -write $$inputfile $${outputfile} ; done;
	$(CBMDISK) -attach $@ -write ./dummyfile "CCCCCextraCCCCCC"
	for inputfile in $(EXASWMDIR)/swm-more/extra/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $@ -write $$inputfile $${outputfile} ; done;
	$(CBMDISK) -attach $@ -write ./dummyfile "CCCCClightCCCCCC"
	for inputfile in $(EXASWMDIR)/swm-more/light/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $@ -write $$inputfile $${outputfile} ; done;
	$(CBMDISK) -attach $@ -write ./dummyfile "CCCCCCbareCCCCCC"
	for inputfile in $(EXASWMDIR)/swm-more/bare/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $@ -write $$inputfile $${outputfile} ; done;
	$(CBMDISK) -attach $@ -write ./dummyfile "CCCCCCdemoCCCCCC"
	for inputfile in $(EXASWMDIR)/swm-more/demo/*.swm ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $@ -write $$inputfile $${outputfile} ; done;

#disk2: more example tunes. (File names with spaces were never written: c1541 got split arguments and the
#error was ignored. They stay off the disk.)
$(BINARYDIR)/$(APPNAME1)-$(APPVERSION)-disk2.d64: $(EXASWMDIR)/swm-more
	$(CBMDISK) -format "sw-vessel tunes,s2" d64 $@
	for inputfile in $(EXASWMDIR)/swm-more/*.swm ; do case "$$inputfile" in *" "*) continue;; esac; \
         outputfile=$${inputfile##*/} ; $(CBMDISK) -attach $@ -write "$$inputfile" "$${outputfile}" ; done;

#SID-Wizard-Vessel instrument-disk
$(BINARYDIR)/$(APPNAME1)-instruments.d64: $(EXASWIDIR)/
	$(CBMDISK) -format "sw$(APPVERSION)-instrument,s3" d64 $@
	for inputfile in $(EXASWIDIR)/*.swi ; do outputfile=$${inputfile##*/} ; \
         $(CBMDISK) -attach $(BINARYDIR)/$(APPNAME1)-instruments.d64 -write $$inputfile $${outputfile} $(KUSS) ; done;

#for test builds
editor: editor.prg
	$(X64) $(XFLAGS) $<

editor.prg: $(SW-SOURCE) $(SW-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SWversion="'$(APPVERSION)'" -o editor-nopack.prg $<
	$(PACKER) sfx sys -q -o editor.prg editor-nopack.prg

exporter: exporter.prg
	$(X64) $(XFLAGS) $<

exporter.prg: $(SM-SOURCE) $(SM-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -D SFX_SUPPORT=0 -D SLOWDOWN_SUPP=0 -D SWP_EXPORT=0 -D SWversion="'$(APPVERSION)'" -o exporter-nopack.prg $<
	$(PACKER) sfx sys -q -o exporter.prg exporter-nopack.prg

SID-Wizard-Vessel-splashed: SID-Wizard-Vessel-splashed.prg
	$(X64) $(XFLAGS) $<

SID-Wizard-Vessel-splashed.prg: $(SWS-SOURCE) $(SWS-SOURCES)
	$(AS) $(AFLAGS) -D SID_AMOUNT=1 -o $@ $<

clean:
	$(RM) $(BINARYDIR)/$(SW-SPLASH) $(BINARYDIR)/$(SW-SPLASH-KERNAL)
	$(RM) $(BINARYDIR)/$(SW-PACK) $(BINARYDIR)/$(SW-EXEC) $(BINARYDIR)/$(SM-PACK) $(BINARYDIR)/$(SM-PACK-KERNAL) $(BINARYDIR)/$(UM-PACK) $(BINARYDIR)/$(SM-EXEC) $(BINARYDIR)/$(UM-EXEC)
	$(RM) $(BINARYDIR)/$(SM-SFX-PACK) $(BINARYDIR)/$(SM-SWP-PACK) $(BINARYDIR)/$(SM-SWP-FX-PACK)
	$(RM) $(BINARYDIR)/$(APPNAME1)-$(APPVERSION)-disk1.d64 $(BINARYDIR)/$(APPNAME1)-$(APPVERSION)-disk2.d64 $(BINARYDIR)/$(APPNAME1)-instruments.d64
	$(RM) $(BINARYDIR)/$(SWM-CONVERTER) $(BINARYDIR)/$(SNG-CONVERTER)
	$(RM) $(BINARYDIR)/$(SWM-CONVERTER).exe $(BINARYDIR)/$(SNG-CONVERTER).exe
	$(RM) $(EXASWMDIR)/xm-exports/*.xm $(EXASWMDIR)/mid-exports/*.mid
	$(RM) $(EXASWMDIR)/xm-imports/*.swm.prg $(EXASWMDIR)/xm-imports/*.swm.P00 $(EXASWMDIR)/xm-imports/*.swm 
	$(RM) $(EXASWMDIR)/mid-imports/*.swm.prg $(EXASWMDIR)/mid-imports/*.swm.P00 $(EXASWMDIR)/mid-imports/*.swm
	$(RM) $(EXASWMDIR)/sng-imports/*.swm $(EXASWMDIR)/sng-imports/todisk/*.swm
	$(RM) editor.prg exporter.prg SID-Wizard-Vessel-splashed.prg
	$(RM) WIZARDLABELS.txt
	$(RM) WIZARD.asm

install: 
	$(CP) $(BINARYDIR)/$(SWM-CONVERTER) $(APPDIR)/
	$(CP) $(BINARYDIR)/$(SNG-CONVERTER) $(APPDIR)/
#Create application-entry and folder for SID-Wizard-Vessel for easy access on Linux
	$(CP) $(APPNAME1).desktop $(DESKDIR)/
	$(CP) ./graphics/$(SW-ICON) $(ICONDIR)/
	$(MD) -p $(APPDIR3)
	$(CP) $(BINARYDIR)/$(SW-SPLASH) $(APPDIR3)/
	$(CP) $(BINARYDIR)/$(SM-PACK) $(APPDIR3)/
	$(CP) $(DOCDIR)/$(DOCNAME1) $(APPDIR3)/
	for filename in $(EXASWIDIR)/*.swi ; do $(CP) $$filename $(APPDIR3)/ ; done;
	for filename in $(EXASWMDIR)/*.swm; do onlyname=$${filename##*/} ; $(CP) $$filename $(APPDIR3)/$${onlyname%.*} ; done;
	for filename in $(EXASWMDIR)/*.sws ; do $(CP) $$filename $(APPDIR3)/ ; done;

uninstall:
	$(RM) $(DESKDIR)/$(APPNAME1).desktop $(ICONDIR)/$(SW-ICON)
	$(RM) $(APPDIR)/$(SWM-CONVERTER) $(APPDIR)/$(SNG-CONVERTER) 
	$(RM) $(APPDIR3)/$(SW-SPLASH) $(APPDIR3)/$(SM-PACK)
	$(RM) $(APPDIR3)/$(DOCNAME1)
#	$(RM) -rf $(APPDIR3)/  #not recommended to delete the whole folder as user can have workfiles there


#========================================================================================================
