import AppKit
let size=NSSize(width:1024,height:1024)
let img=NSImage(size:size)
let mark=NSImage(contentsOfFile:"web/mark.svg")!
img.lockFocus()
NSColor(red:0.98,green:0.965,blue:0.93,alpha:1).setFill()
NSBezierPath(roundedRect:NSRect(x:88,y:88,width:848,height:848),xRadius:196,yRadius:196).fill()
mark.draw(in:NSRect(x:183,y:202,width:658,height:658))
img.unlockFocus()
let file=NSBitmapImageRep(data:img.tiffRepresentation!)!.representation(using:.png,properties:[:])!
try file.write(to:URL(fileURLWithPath:"build/logo.png"))
