import Testing
import FreefallCore
@testable import FreefallClient

@Suite struct TalkDuringDriveTests {
    @Test func voiceDoesNotTakeOver() {
        let t = UserInputTap(clock: SessionClock())
        t.agentBusy = { true }
        t.talkChord = Shortcut("ctrl+shift+space")
        #expect(t.handle(.init(kind:.flagsChanged, time:1, flags:0x40000)) == .ignore)
        #expect(t.handle(.init(kind:.flagsChanged, time:1.04, flags:0x60000)) == .ignore)
        #expect(t.handle(.init(kind:.keyDown, keyCode:49, time:1.1)) == .ignore)
        t.talkBegan()
        #expect(t.handle(.init(kind:.keyUp, keyCode:49, time:2)) == .ignore)
        t.talkEnded()
        #expect(t.handle(.init(kind:.flagsChanged, time:2.1, flags:0x40000)) == .ignore)
        #expect(t.handle(.init(kind:.flagsChanged, time:2.2, flags:0)) == .ignore)
        #expect(t.handle(.init(kind:.keyDown, keyCode:0, time:3)) == .interrupt)
        t.talkBegan()
        #expect(t.handle(.init(kind:.mouseDown, time:3.1)) == .interrupt)
        #expect(t.handle(.init(kind:.keyDown, keyCode:53, time:3.2)) == .interrupt)
        #expect(t.handle(.init(kind:.keyDown, keyCode:53, time:3.3)) == .killAll)
    }
}
