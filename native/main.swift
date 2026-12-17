import Cocoa
import WebKit
import UniformTypeIdentifiers

let origin = "http://127.0.0.1:18762"
final class App: NSObject, NSApplicationDelegate, WKUIDelegate, WKNavigationDelegate, WKScriptMessageHandler {
    var window: NSWindow!
    var web: WKWebView!
    var process = Process()
    let pipe = Pipe()
    var quitting = false
    let smoke = CommandLine.arguments.contains("--smoke")

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        let appMenu = NSMenu()
        menu.addItem(withTitle:"", action:nil, keyEquivalent:"").submenu = appMenu
        appMenu.addItem(withTitle:"退出墨识",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q")
        let edit = NSMenu(title:"编辑")
        menu.addItem(withTitle:"", action:nil, keyEquivalent:"").submenu = edit
        for (name,selector,key) in [("撤销","undo:","z"),("重做","redo:","Z"),("剪切","cut:","x"),("复制","copy:","c"),("粘贴","paste:","v"),("全选","selectAll:","a")] {
            edit.addItem(withTitle:name,action:Selector(selector),keyEquivalent:key)
        }
        let windows = NSMenu(title:"窗口")
        menu.addItem(withTitle:"", action:nil, keyEquivalent:"").submenu = windows
        windows.addItem(withTitle:"关闭",action:#selector(NSWindow.performClose(_:)),keyEquivalent:"w")
        windows.addItem(withTitle:"最小化",action:#selector(NSWindow.performMiniaturize(_:)),keyEquivalent:"m")
        NSApp.mainMenu = menu
        let rect = NSScreen.main?.visibleFrame ?? NSRect(x:0,y:0,width:1440,height:900)
        window = NSWindow(contentRect:NSRect(x:0,y:0,width:min(1440,rect.width*0.92),height:min(900,rect.height*0.9)),
                          styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title = "墨识"
        window.minSize=NSSize(width:840,height:610)
        window.center()
        let config = WKWebViewConfiguration()
        config.userContentController.add(self,name:"native")
        web = WKWebView(frame:window.contentView!.bounds,configuration:config)
        web.uiDelegate=self
        web.navigationDelegate=self
        window.contentView=web
        window.isReleasedWhenClosed=false
        window.makeKeyAndOrderFront(nil)
        if !smoke {NSApp.activate(ignoringOtherApps:true)}
        web.loadHTMLString("<body style='display:grid;place-content:center;background:#faf8f3;font:20px Songti SC;letter-spacing:3px'>墨识　·　正在载入本机模型…</body>",baseURL:nil)
        process.executableURL=Bundle.main.resourceURL!.appendingPathComponent("MoshiEngine/MoshiEngine")
        process.arguments=["18762"]
        process.standardOutput=pipe
        process.terminationHandler={_ in DispatchQueue.main.async{
            if !self.quitting {self.fail("请检查是否已打开另一个墨识窗口，或本机端口 18762 已被占用。")}
        }}
        do {try process.run()} catch {fail(error.localizedDescription);return}
        DispatchQueue.global().async {
            let data = self.pipe.fileHandleForReading.availableData
            guard String(data:data,encoding:.utf8)?.contains(origin)==true else{return}
            DispatchQueue.main.async{self.web.load(URLRequest(url:URL(string:origin)!))}
        }
    }
    func fail(_ reason:String) {
        if smoke {print("FAIL",reason);NSApp.terminate(nil);return}
        let alert=NSAlert()
        alert.messageText="本机识别服务未能运行"
        alert.informativeText=reason
        alert.runModal()
        NSApp.terminate(nil)
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool {true}
    func applicationWillTerminate(_ notification:Notification) {
        quitting=true
        if process.isRunning {process.terminate();process.waitUntilExit()}
    }
    func webView(_ webView:WKWebView,decidePolicyFor action:WKNavigationAction,decisionHandler:@escaping(WKNavigationActionPolicy)->Void) {
        let url=action.request.url?.absoluteString ?? ""
        decisionHandler(url.hasPrefix(origin+"/") || url=="about:blank" ? .allow:.cancel)
    }
    func webView(_ webView:WKWebView,runOpenPanelWith parameters:WKOpenPanelParameters,initiatedByFrame frame:WKFrameInfo,completionHandler:@escaping([URL]?)->Void) {
        let panel=NSOpenPanel()
        panel.allowedContentTypes=[.jpeg,.png,.webP,.tiff,.bmp,.gif]
        panel.beginSheetModal(for:window){result in completionHandler(result == .OK ? panel.urls:nil)}
    }
    func userContentController(_ controller:WKUserContentController,didReceive message:WKScriptMessage) {
        guard message.frameInfo.isMainFrame,message.frameInfo.securityOrigin.host=="127.0.0.1",
              let body=message.body as? [String:String],let text=body["text"] else{return}
        if body["action"]=="copy" {
            NSPasteboard.general.clearContents()
            NSPasteboard.general.setString(text,forType:.string)
        }else if body["action"]=="save", let name=body["name"] {
            let panel=NSSavePanel()
            panel.nameFieldStringValue=name
            panel.beginSheetModal(for:window){response in
                guard response == .OK,let url=panel.url else{return}
                do {
                    if body["encoding"]=="base64", let data=Data(base64Encoded:text) {
                        try data.write(to:url,options:.atomic)
                    } else {try text.write(to:url,atomically:true,encoding:.utf8)}
                }
                catch {NSAlert(error:error).runModal()}
            }
        }
    }
    func webView(_ webView:WKWebView,didFinish navigation:WKNavigation!) {
        guard smoke,webView.url?.host=="127.0.0.1" else{return}
        webView.callAsyncJavaScript("""
        location.hash='studio';
        await recognize(await (await fetch('/note.png')).blob());
        return [document.querySelector('#output').value,document.querySelectorAll('.token').length,document.querySelectorAll('.tile').length];
        """,arguments:[:],in:nil,in:.page){result in
            print("NATIVE",result)
            NSApp.terminate(nil)
        }
    }
}
let app=NSApplication.shared
let delegate=App()
app.delegate=delegate
app.setActivationPolicy(.regular)
app.run()
