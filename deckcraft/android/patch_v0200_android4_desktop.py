"""DeckCraft Android.4 desktop controls overlay, after the approved Android.3 patches."""
from pathlib import Path
import sys,re
root=Path(sys.argv[1])
ui=root/'source/deckcraft/crates/ui-egui/src'
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a[:100],s.count(a))
    p.write_text(s.replace(a,b,1))

# One catalogue for Android-specific bindings, displayed hints and conflict audit.
(ui/'desktop.rs').write_text(r'''
use crate::{SlideApp, backstage, menus};
use egui::{Context, Event, Key, Id};
use serde_json::json;
use std::collections::BTreeMap;

const ROWS: &[(&str,&str,&str,&str)] = &[
    ("File","New presentation","Ctrl+N","file.new"),
    ("File","Open presentation","Ctrl+O","app.openDialog"),
    ("File","Save","Ctrl+S","file.save"),
    ("File","Save As","Ctrl+Shift+S","app.saveAsDialog"),
    ("File","Print","Ctrl+P","app.print"),
    ("File","Close document","Ctrl+W","app.closePresentation"),
    ("Edit","Undo","Ctrl+Z","edit.undo"),
    ("Edit","Redo","Ctrl+Y","edit.redo"),
    ("Edit","Redo (alternative)","Ctrl+Shift+Z","edit.redo"),
    ("Edit","Cut","Ctrl+X","edit.cut"),
    ("Edit","Copy","Ctrl+C","edit.copy"),
    ("Edit","Paste","Ctrl+V","edit.paste"),
    ("Edit","Select all in focused pane","Ctrl+A","edit.selectAll"),
    ("Edit","Duplicate object or focused slide","Ctrl+D","edit.duplicate"),
    ("Edit","Find","Ctrl+F","app.find"),
    ("Edit","Replace","Ctrl+H","app.replace"),
    ("Edit","Hyperlink","Ctrl+K","app.hyperlink"),
    ("Objects","Group","Ctrl+G","arrange.group"),
    ("Objects","Ungroup","Ctrl+Shift+G","arrange.ungroup"),
    ("Objects","Bring to front","Ctrl+Shift+]","arrange.bringToFront"),
    ("Objects","Send to back","Ctrl+Shift+[","arrange.sendToBack"),
    ("Text","Bold","Ctrl+B","format.bold"),
    ("Text","Italic","Ctrl+I","format.italic"),
    ("Text","Underline","Ctrl+U","format.underline"),
    ("Text","Align left","Ctrl+L","format.alignLeft"),
    ("Text","Centre","Ctrl+E","format.alignCenter"),
    ("Text","Align right","Ctrl+R","format.alignRight"),
    ("Text","Justify","Ctrl+J","format.justify"),
    ("Text","Copy formatting / arm painter","Ctrl+Shift+C","format.painter"),
    ("Text","Apply armed format painter, otherwise paste text","Ctrl+Shift+V","format.painterApply"),
    ("Slides","New slide","Ctrl+M","slide.new"),
    ("Slides","Duplicate slide","Ctrl+Shift+D","slide.duplicate"),
    ("Slides","Move focused single slide up/down","Ctrl+Up / Down","slide.move"),
    ("Slides","Previous / next slide (no object focus)","Page Up / Down","slide.next"),
    ("Slides","First / last slide (no object focus)","Home / End","slide.first"),
    ("Slides","Start slideshow","F5","show.start"),
    ("Slides","Start from current slide","Shift+F5","show.start"),
    ("View","Fit to window","Ctrl+0","view.fit"),
    ("View","Collapse ribbon","Ctrl+F1","view.collapseRibbon"),
    ("View","Keyboard reference","F1","desktop.shortcuts"),
    ("View","Ribbon tab KeyTips","Alt (tap) / F10","desktop.keytips"),
    ("Mouse","Context menu","Right-click","desktop.context"),
    ("Mouse","Constrain move / resize","Shift+Drag","desktop.constrain"),
    ("Mouse","Duplicate objects by dragging","Alt+Drag","desktop.duplicate"),
    ("Mouse","Select multiple objects","Shift+Click / Ctrl+Click","desktop.select"),
    ("Mouse","Zoom canvas","Ctrl+Scroll","desktop.zoom"),
    ("Mouse","Pan zoomed canvas","Space+Drag / Middle drag","desktop.pan"),
    ("Objects","Nudge / larger nudge / fine nudge","Arrow / Shift+Arrow / Alt+Arrow","desktop.nudge"),
    ("Objects","Edit object text","F2","text.edit"),
    ("General","Cancel / dismiss, never minimise","Esc","desktop.escape"),
];

fn panel_id() -> Id { Id::new("deckcraft.desktop.reference") }
fn tips_id() -> Id { Id::new("deckcraft.desktop.keytips") }
pub fn panel_open(ctx:&Context)->bool {ctx.data(|d|d.get_temp::<bool>(panel_id()).unwrap_or(false))}
pub fn tips_open(ctx:&Context)->bool {ctx.data(|d|d.get_temp::<bool>(tips_id()).unwrap_or(false))}
pub fn open_panel(ctx:&Context){ctx.data_mut(|d|{d.insert_temp(panel_id(),true);d.insert_temp(tips_id(),false);});ctx.request_repaint();}
fn set_tips(ctx:&Context,on:bool){ctx.data_mut(|d|d.insert_temp(tips_id(),on));ctx.request_repaint();}

pub fn tip_for(tab:&str)->Option<&'static str>{
    match tab {"File"=>Some("F"),"Home"=>Some("H"),"Insert"=>Some("N"),"Draw"=>Some("J"),
        "Design"=>Some("G"),"Transitions"=>Some("T"),"Animations"=>Some("A"),
        "Slide Show"=>Some("S"),"Record"=>Some("C"),"Review"=>Some("R"),"View"=>Some("W"),_=>None}
}

pub fn hint(id:&str)->Option<&'static str>{
    ROWS.iter().find(|r|r.3==id).map(|r|r.2)
}
fn normalize(s:&str)->String{s.replace("Cmd+","Ctrl+").replace(" ","").to_ascii_lowercase()}

pub fn conflicts(app:&SlideApp)->Vec<(String,Vec<String>)>{
    let mut map:BTreeMap<String,Vec<String>>=BTreeMap::new();
    let mut add=|key:&str,id:&str|{
        if key.contains(" / ") || key.contains("Drag") || key.contains("Click") || key.contains("Scroll"){return;}
        let ids=map.entry(normalize(key)).or_default();
        if !ids.iter().any(|x|x==id){ids.push(id.to_owned());}
    };
    for r in ROWS {add(r.2,r.3);}
    for c in app.session.commands(){if let Some(sc)=c.shortcut{add(sc,c.id);}}
    for c in crate::UI_COMMANDS{if let Some(sc)=c.2{add(sc,c.0);}}
    map.into_iter().filter(|(_,v)|v.len()>1).collect()
}

pub fn route(app:&mut SlideApp,ctx:&Context,events:&[Event])->bool{
    if panel_open(ctx){
        if events.iter().any(|e|matches!(e,Event::Key{key:Key::Escape,pressed:true,..})){
            ctx.data_mut(|d|d.insert_temp(panel_id(),false));
        }
        return true;
    }
    if app.dialog.is_some()||app.palette.is_some()||app.show.is_some(){set_tips(ctx,false);return false;}
    for e in events{
        let Event::Key{key,pressed:true,repeat:false,modifiers:m,..}=e else{continue};
        let ctrl=m.ctrl||m.command;
        if *key==Key::F1&&!ctrl&&!m.alt&&!m.shift{open_panel(ctx);return true;}
        if *key==Key::F10&&!ctrl&&!m.alt&&!m.shift{set_tips(ctx,!tips_open(ctx));return true;}
        if tips_open(ctx){
            if *key==Key::Escape{set_tips(ctx,false);return true;}
            if ctrl||m.alt{set_tips(ctx,false);return false;}
            let tab=match key{Key::F=>"File",Key::H=>"Home",Key::N=>"Insert",Key::J=>"Draw",Key::G=>"Design",
                Key::T=>"Transitions",Key::A=>"Animations",Key::S=>"Slide Show",Key::C=>"Record",Key::R=>"Review",Key::W=>"View",_=>return true};
            if tab=="File"{app.open_backstage(backstage::Page::Home);}
            else if app.session.active().is_some(){app.close_backstage();app.ui.tab=tab.to_owned();app.ui.ribbon_collapsed=false;}
            set_tips(ctx,false);
            return true;
        }
        // A modal or an active drawing gesture must never receive document shortcuts.
        if app.session.tool.dragging()||app.session.tool.drawing_freeform(){continue;}
        if !ctrl||m.alt{continue;}
        let has_doc=app.session.active().is_some();
        // Global file commands before stock widget/editor focus filters, except
        // Save As which keeps the existing Android.3 acknowledged native route.
        if !m.shift{
            if *key==Key::N{let _=app.run("file.new",json!({}));return true;}
            if *key==Key::O || has_doc&&matches!(key,Key::S|Key::P){
                return menus::ui_shortcut(app,*key,deckcraft_engine::Mods{cmd:true,shift:false,alt:false});
            }
        }
        if !has_doc||app.backstage_open()||crate::framework::widget_has_keyboard(ctx){continue;}
        let editing=app.session.active().is_some_and(|d|d.selection.text.is_some());
        let slides=app.slides_list_focused();
        let command=match (*key,m.shift){
            (Key::M,false) if !editing=>Some("slide.new"),
            (Key::D,true) if !editing=>Some("slide.duplicate"),
            (Key::D,false) if slides&&!editing=>Some("slide.duplicate"),
            (Key::G,false) if !editing&&!slides=>Some("arrange.group"),
            (Key::G,true) if !editing&&!slides=>Some("arrange.ungroup"),
            (Key::V,true) if app.session.painter.is_some()=>Some("format.painterApply"),
            _=>None
        };
        if let Some(id)=command{
            if let Err(err)=app.run(id,json!({})){app.set_status(err.to_string());}
            return true;
        }
        if slides&&!editing&&!m.shift&&matches!(key,Key::ArrowUp|Key::ArrowDown){
            let Some(d)=app.session.active() else{return true};
            if d.selection.slides.len()>1{return true;}
            let from=d.selection.slide;
            let to=if *key==Key::ArrowUp{from.saturating_sub(1)}else{(from+1).min(d.doc.slides.len().saturating_sub(1))};
            if from!=to{if let Err(err)=app.run("slide.move",json!({"from":from,"to":to})){app.set_status(err.to_string());}}
            return true;
        }
    }
    false
}

pub fn panel(app:&SlideApp,ctx:&Context){
    if !panel_open(ctx){return;}
    let mut close=false;
    egui::Modal::new(Id::new("deckcraft.desktop.shortcuts.modal")).show(ctx,|ui|{
        ui.set_width((ctx.content_rect().width()-48.0).clamp(280.0,650.0));
        ui.horizontal(|ui|{ui.heading("Keyboard shortcuts");if ui.button("Close  Esc").clicked(){close=true;}});
        ui.label("Desktop controls · context-aware · Android physical keyboard");
        let query_id=panel_id().with("query");
        let mut query=ui.data_mut(|d|d.get_temp::<String>(query_id).unwrap_or_default());
        ui.add(egui::TextEdit::singleline(&mut query).hint_text("Search commands or shortcuts…").desired_width(f32::INFINITY));
        ui.data_mut(|d|d.insert_temp(query_id,query.clone()));
        let q=query.trim().to_lowercase();
        ui.separator();
        egui::ScrollArea::vertical().max_height((ctx.content_rect().height()-230.0).clamp(180.0,520.0)).show(ui,|ui|{
            let mut last="";
            for (category,label,key,id) in ROWS{
                if !q.is_empty()&&!format!("{category} {label} {key} {id}").to_lowercase().contains(&q){continue;}
                if last!=*category{ui.add_space(8.0);ui.strong(*category);last=category;}
                ui.horizontal(|ui|{
                    ui.add_sized([ui.available_width()*0.61,26.0],egui::Label::new(*label));
                    ui.label(egui::RichText::new(*key).monospace());
                });
            }
            ui.separator();
            ui.collapsing("Additional registered commands",|ui|{
                for c in app.session.commands(){
                    if let Some(sc)=c.shortcut{
                        if ROWS.iter().any(|r|r.3==c.id){continue;}
                        let key=crate::ribbon::pretty_shortcut(sc);
                        if q.is_empty()||format!("{} {} {}",c.label,c.id,key).to_lowercase().contains(&q){ui.label(format!("{} — {}",c.label,key));}
                    }
                }
            });
            let conflicts=conflicts(app);
            ui.collapsing(format!("Shortcut conflict audit ({})",conflicts.len()),|ui|{
                ui.label("Existing bindings are not silently overwritten. Context determines which command is available.");
                for (key,ids) in conflicts{ui.label(format!("{key}: {}",ids.join(" / ")));}
                ui.label("Ctrl+Shift+V: apply armed format painter, otherwise preserve existing paste-text operation.");
                ui.label("Alt+Drag duplicates; Ctrl/Shift+Click retain multi-selection.");
            });
        });
    });
    if close{ctx.data_mut(|d|d.insert_temp(panel_id(),false));}
}

#[cfg(test)]
mod tests{
    use super::*;
    #[test] fn desktop_catalogue_has_unique_primary_bindings(){
        let mut seen=std::collections::HashSet::new();
        for r in ROWS{assert!(seen.insert(normalize(r.2)),"duplicate catalogue binding: {}",r.2);}
        let tabs=["File","Home","Insert","Draw","Design","Transitions","Animations","Slide Show","Record","Review","View"];
        let mut tips=std::collections::HashSet::new();
        for tab in tabs{assert!(tips.insert(tip_for(tab).unwrap()));}
    }
}
''')
edit(ui/'lib.rs','pub mod menus;','pub mod menus;\nmod desktop;')
edit(ui/'app/keys.rs','        let viewport = self.ime_viewport_or(ctx);\n        if self.session.active().is_none() {',
    '''        let viewport = self.ime_viewport_or(ctx);
        #[cfg(any(target_os = "android", test))]
        if crate::desktop::route(self, ctx, &events) {
            self.suspend_ime_reset(viewport);
            self.route_ime_controls_only(ctx, &events);
            self.drain_requests();
            return;
        }
        if self.session.active().is_none() {''')
edit(ui/'app.rs','        self.ui_inner(ui);','''        self.ui_inner(ui);
        #[cfg(any(target_os = "android", test))]
        crate::desktop::panel(self, &ctx);''')
edit(ui/'lib.rs','                        ui.menu_button("Presentation Shortcuts", |ui| {',
    '''                        if ui.add_sized([260.0,28.0],egui::Button::new("").left_text("Keyboard Shortcuts…  F1")).clicked() {
                            crate::desktop::open_panel(ui.ctx());
                            ui.close();
                        }
                        ui.menu_button("Presentation Shortcuts", |ui| {''')
edit(ui/'lib.rs','        self.dialog.is_some()\n            || self.palette.is_some()',
    '''        self.dialog.is_some()
            || crate::desktop::panel_open(ctx)
            || crate::desktop::tips_open(ctx)
            || self.palette.is_some()''')
# Android-only shortcut hints, using existing ribbon styles and actual catalogue.
edit(ui/'ribbon.rs','    let sc = deckcraft_engine::find_command(id).and_then(|c| c.shortcut).or_else(|| crate::UI_COMMANDS.iter().find(|c| c.0 == id).and_then(|c| c.2));',
    '''    #[cfg(target_os = "android")]
    if let Some(s)=crate::desktop::hint(id){return format!("{label} ({s})");}
    let sc = deckcraft_engine::find_command(id).and_then(|c| c.shortcut).or_else(|| crate::UI_COMMANDS.iter().find(|c| c.0 == id).and_then(|c| c.2));''')
edit(ui/'ribbon.rs','    let r = small_button(ui, icon, label, en, false);\n    if r.clicked() {',
    '''    let r = small_button(ui, icon, label, en, false);
    #[cfg(target_os = "android")]
    let r = r.on_hover_text(tip(id,label));
    if r.clicked() {''')
p=ui/'ribbon.rs'
s=p.read_text()
for anchor,tab in [('            ui.painter().text(r.center(), Align2::CENTER_CENTER, "File", theme::font(13.0), t.text);','"File"'),('            ui.painter().text(r.center(), Align2::CENTER_CENTER, label, f, col);','name')]:
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+'''
            #[cfg(target_os = "android")]
            if crate::desktop::tips_open(ui.ctx()) {
                if let Some(key)=crate::desktop::tip_for('''+tab+''') {
                    let badge=Rect::from_center_size(pos2(r.center().x,r.max.y-2.0),vec2(17.0,16.0));
                    ui.painter().rect_filled(badge,CornerRadius::same(3),t.text);
                    ui.painter().text(badge.center(),Align2::CENTER_CENTER,key,theme::bold(10.0),t.chrome);
                }
            }''',1)
p.write_text(s)
# Shift-nudge preserves the engine's table-cell extension and normal/fine nudge.
p=root/'source/deckcraft/crates/engine/src/keys.rs'
edit(p,'            let step = if mods.alt { 1.0 } else { 6.0 };',
    '''            let step = if mods.alt { 1.0 } else if cfg!(target_os = "android") && mods.shift { 12.0 } else { 6.0 };''')
# Canvas: control wheel fallback, space/middle pan with exclusive drag ownership.
p=ui/'canvas.rs'
edit(p,'    let zooming = (resp.hovered() || touch_zoom_anchor.is_some()) && (zoom_delta - 1.0).abs() > 1e-3;',
    '''    #[cfg(target_os = "android")]
    // Keep the protected Android pinch anchor and touch-pan routing. The
    // fallback is solely for a hovered canvas receiving a desktop Ctrl-wheel.
    let zoom_delta = if resp.hovered() && touch_zoom_anchor.is_none() && !touch_pan_active
        && app.dialog.is_none() && app.palette.is_none() && !app.backstage_open()
        && !crate::desktop::panel_open(ui.ctx())
        && (zoom_delta - 1.0).abs() <= 1e-3
        && ui.input(|i| (i.modifiers.ctrl || i.modifiers.command)
            && i.events.iter().any(|e| matches!(e, egui::Event::MouseWheel { .. })))
        && wheel.y.abs() > 0.1 { (wheel.y * 0.0025).exp().clamp(0.75,1.33) } else {zoom_delta};
    let zooming = (resp.hovered() || touch_zoom_anchor.is_some()) && (zoom_delta - 1.0).abs() > 1e-3;''')
edit(p,'    offset.x = offset.x.clamp(0.0, overflow.x);',
    '''    #[cfg(target_os = "android")]
    let desktop_pan = {
        let id=scroll_id.with("desktop_pan");
        let before=ui.data_mut(|d|d.get_temp::<bool>(id).unwrap_or(false));
        let safe= !touch_pan_active && touch_zoom_anchor.is_none()
            && app.dialog.is_none() && app.palette.is_none() && !app.backstage_open()
            && !crate::desktop::panel_open(ui.ctx())
            && !app.session.tool.dragging() && !app.session.tool.drawing_freeform()
            && !crate::framework::widget_has_keyboard(ui.ctx())
            && app.session.active().is_some_and(|d|d.selection.text.is_none());
        let (start,held,delta)=ui.input(|i|{
            let space=i.key_down(egui::Key::Space);
            let middle=egui::PointerButton::Middle;
            ((space && i.pointer.primary_pressed()) || i.pointer.button_pressed(middle),
             i.pointer.primary_down() || i.pointer.button_down(middle), i.pointer.delta())
        });
        let active=safe&&held&&(before||(start&&resp.hovered()&&!on_bar));
        if active {offset-=delta;ui.ctx().set_cursor_icon(egui::CursorIcon::Grabbing);}
        ui.data_mut(|d|d.insert_temp(id,active));
        active||before
    };
    #[cfg(not(target_os = "android"))]
    let desktop_pan=false;
    offset.x = offset.x.clamp(0.0, overflow.x);''')
edit(p,'    pointer(app, ui, &resp, xf);','    if !desktop_pan { pointer(app, ui, &resp, xf); }')
canvas=p.read_text()
for protected in ('deckcraft_android_pinch_anchor','let zooming = (resp.hovered() || touch_zoom_anchor.is_some())','zooming.then_some(touch_zoom_anchor.or(hover))','(resp.hovered() || on_bar || touch_pan_active) && !zooming','offset -= frame_scroll;','let desktop_pan = {'):
    assert protected in canvas, ('Android canvas regression',protected)
print('PASS: desktop Ctrl-wheel and pan added without replacing protected touch-pinch anchor or trackpad smoothing')
# Native global file shortcuts and tap-Alt KeyTips (F10 is the transport key).
java=root/'templates/android/SafActivity.java'
s=java.read_text()
anchor='    private final java.util.concurrent.atomic.AtomicBoolean dkBackKeyHeld ='
assert s.count(anchor)==1
helper=r'''
    private final java.util.concurrent.atomic.AtomicBoolean dkAltCandidate =
        new java.util.concurrent.atomic.AtomicBoolean(false);
    private final java.util.concurrent.atomic.AtomicBoolean dkAltHeld =
        new java.util.concurrent.atomic.AtomicBoolean(false);
    private final java.util.Set<Integer> dkDesktopHeld =
        java.util.Collections.synchronizedSet(new java.util.HashSet<>());

    private boolean dkCaptureDesktop(KeyEvent e) {
        if (e == null || (e.getFlags() & KeyEvent.FLAG_SOFT_KEYBOARD) != 0) return false;
        int key=e.getKeyCode(), action=e.getAction();
        boolean alt=key==KeyEvent.KEYCODE_ALT_LEFT || key==KeyEvent.KEYCODE_ALT_RIGHT;
        if (alt) {
            if (action==KeyEvent.ACTION_DOWN && !dkAltHeld.getAndSet(true))
                dkAltCandidate.set(!e.isCtrlPressed() && !e.isMetaPressed() && !e.isShiftPressed());
            if (action==KeyEvent.ACTION_UP && dkAltHeld.getAndSet(false) && dkAltCandidate.getAndSet(false) && !dkDialogActive)
                dkQueueNavigation(6);
            return false; // never suppress real modifier state or Alt+F
        }
        if (action==KeyEvent.ACTION_DOWN && dkAltHeld.get()) dkAltCandidate.set(false);
        if (action==KeyEvent.ACTION_UP && dkDesktopHeld.remove(key)) return true;
        if (dkDialogActive || action!=KeyEvent.ACTION_DOWN) return false;
        int command=0;
        if (key==KeyEvent.KEYCODE_F10 && !e.isCtrlPressed() && !e.isAltPressed() && !e.isShiftPressed() && !e.isMetaPressed()) command=6;
        else if (e.isCtrlPressed() && !e.isAltPressed() && !e.isShiftPressed() && !e.isMetaPressed()) {
            switch(key) {
                case KeyEvent.KEYCODE_N: command=7; break;
                case KeyEvent.KEYCODE_O: command=8; break;
                case KeyEvent.KEYCODE_S: command=9; break;
                case KeyEvent.KEYCODE_P: command=10; break;
                default: break;
            }
        }
        if (command==0) return false;
        if (dkDesktopHeld.add(key) && e.getRepeatCount()==0) dkQueueNavigation(command);
        return true;
    }

'''
s=s.replace(anchor,helper+anchor,1)
s,n=re.subn(r'(?m)^([ \t]*)if \(dkCaptureBackKey\(event\) \|\| dkCaptureEscape\(event\) \|\| dkCaptureSaveAs\(event\)\) return true;',r'\1if (dkCaptureDesktop(event)) return true;\n\1if (dkCaptureBackKey(event) || dkCaptureEscape(event) || dkCaptureSaveAs(event)) return true;',s)
assert n==7,n
java.write_text(s)
bridge=root/'templates/android/dcs_bridge.rs'
edit(bridge,'if !(1..=5).contains(&action) { break; }','if !(1..=10).contains(&action) { break; }')
p=bridge
s=p.read_text()
m=re.search(r'(?m)^([ \t]*)if action == 5 \{',s)
assert m
indent=m.group(1)
extra=r'''if action >= 6 {
    let key = match action { 6=>egui::Key::F10,7=>egui::Key::N,8=>egui::Key::O,9=>egui::Key::S,10=>egui::Key::P,_=>continue };
    let modifiers = if action==6 {egui::Modifiers::NONE} else {egui::Modifiers {ctrl:true,command:true,..Default::default()}};
    let already=raw_input.events.iter().any(|e|matches!(e,egui::Event::Key {key:k,pressed:true,modifiers:m,..} if *k==key && (m.ctrl||m.command)==(action!=6) && !m.shift && !m.alt));
    if !already {
        for pressed in [true,false] {
            raw_input.events.push(egui::Event::Key {key,physical_key:Some(key),pressed,repeat:false,modifiers});
        }
    }
    continue;
}
'''
s=s[:m.start()]+''.join(indent+line+'\n' for line in extra.splitlines())+s[m.start():]
p.write_text(s)
assert 'confirmed_back = true' in s
assert 'dkQueueNavigation(systemBack ? 5 : 3)' in java.read_text()
assert 'dkQueueNavigation(4)' in java.read_text()
print('PASS: Android.4 desktop catalogue, context routing, Alt tab KeyTips, menu hints, conflict audit, pan and wheel fallback staged')
