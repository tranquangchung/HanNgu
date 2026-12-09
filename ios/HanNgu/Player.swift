import AVFoundation
import MediaPlayer

/// Background playlist: Chinese clip × repeat → optional Vietnamese meaning (clip, else AVSpeech vi-VN) → gap → next,
/// until the sleep timer ends. A silent loop runs during gaps so iOS keeps the app alive with the screen locked.
final class Player: NSObject, AVAudioPlayerDelegate, AVSpeechSynthesizerDelegate {
    static let shared = Player()
    struct Item { let zh, py, vi, src, a, va: String }

    var onState: ((String) -> Void)?
    private var items: [Item] = []
    private var rep = 1, gap = 2.0, minutes = 0, readVi = false
    private var idx = 0, count = 0, playing = false, endAt: Date?
    private var player: AVAudioPlayer?, silence: AVAudioPlayer?
    private var pendingWork: DispatchWorkItem?
    private var after: (() -> Void)?
    private let speech = AVSpeechSynthesizer()
    private let root = Bundle.main.resourceURL!.appendingPathComponent("www")

    override init() {
        super.init()
        speech.delegate = self
        let rc = MPRemoteCommandCenter.shared()
        rc.playCommand.addTarget { [weak self] _ in self?.setPlaying(true); return .success }
        rc.pauseCommand.addTarget { [weak self] _ in self?.setPlaying(false); return .success }
        rc.togglePlayPauseCommand.addTarget { [weak self] _ in self?.toggle(); return .success }
        rc.nextTrackCommand.addTarget { [weak self] _ in self?.jump(1); return .success }
        rc.previousTrackCommand.addTarget { [weak self] _ in self?.jump(-1); return .success }
    }

    static func quote(_ s: String) -> String {
        let d = try! JSONSerialization.data(withJSONObject: [s]); let t = String(data: d, encoding: .utf8)!
        return String(t.dropFirst().dropLast())
    }

    func start(json: String) {
        guard let o = try? JSONSerialization.jsonObject(with: Data(json.utf8)) as? [String: Any],
              let arr = o["items"] as? [[String: Any]], !arr.isEmpty else { return }
        items = arr.map { Item(zh: $0["zh"] as? String ?? "", py: $0["py"] as? String ?? "", vi: $0["vi"] as? String ?? "",
                               src: $0["src"] as? String ?? "", a: $0["a"] as? String ?? "", va: $0["va"] as? String ?? "") }
        rep = max(1, o["rep"] as? Int ?? 1); gap = Double(o["gap"] as? Int ?? 2)
        minutes = o["min"] as? Int ?? 0; readVi = o["vi"] as? Bool ?? false
        idx = 0; count = 0
        endAt = minutes > 0 ? Date().addingTimeInterval(Double(minutes) * 60) : nil
        try? AVAudioSession.sharedInstance().setCategory(.playback, mode: .spokenAudio)
        try? AVAudioSession.sharedInstance().setActive(true)
        setPlaying(true)
    }

    func toggle() { setPlaying(!playing) }

    func jump(_ d: Int) {
        guard !items.isEmpty else { return }
        idx = (idx + d + items.count) % items.count; count = 0
        if playing { setPlaying(true) } else { publish() }
    }

    func stop() {
        cancel(); playing = false; items = []; silence?.stop()
        MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        publish()
    }

    private func setPlaying(_ on: Bool) {
        guard !items.isEmpty else { return }
        cancel(); playing = on
        if on {
            if let e = endAt, e <= Date() { endAt = minutes > 0 ? Date().addingTimeInterval(Double(minutes) * 60) : nil }
            startSilence(); playChinese()
        } else { silence?.stop() }
        publish()
    }

    private func cancel() {
        pendingWork?.cancel(); pendingWork = nil; after = nil
        player?.stop(); player = nil
        if speech.isSpeaking { speech.stopSpeaking(at: .immediate) }
    }

    private func later(_ s: Double, _ f: @escaping () -> Void) {
        let w = DispatchWorkItem { [weak self] in if self?.playing == true { f() } }
        pendingWork = w; DispatchQueue.main.asyncAfter(deadline: .now() + s, execute: w)
    }

    private func playChinese() {
        guard playing else { return }
        if let e = endAt, Date() >= e { stop(); return }
        play(items[idx].a) { [weak self] in self?.afterChinese() }
    }

    private func afterChinese() {
        count += 1
        if count < rep { later(gap / 2) { [weak self] in self?.playChinese() }; return }
        let it = items[idx]
        if readVi && !it.vi.isEmpty {
            later(0.3) { [weak self] in
                guard let self else { return }
                if !it.va.isEmpty { self.play(it.va) { [weak self] in self?.next() } }
                else {
                    self.after = { [weak self] in self?.next() }
                    let u = AVSpeechUtterance(string: it.vi); u.voice = AVSpeechSynthesisVoice(language: "vi-VN")
                    self.speech.speak(u)
                }
            }
        } else { next() }
    }

    private func next() {
        count = 0; idx = (idx + 1) % items.count; publish()
        later(gap) { [weak self] in self?.playChinese() }
    }

    private func play(_ path: String, done: @escaping () -> Void) {
        player?.stop()
        guard !path.isEmpty, let p = try? AVAudioPlayer(contentsOf: root.appendingPathComponent(path)) else {
            later(0.4, done); return
        }
        after = done; p.delegate = self; player = p; p.play()
    }

    func audioPlayerDidFinishPlaying(_ p: AVAudioPlayer, successfully ok: Bool) {
        guard p === player, playing, let f = after else { return }
        after = nil; f()
    }

    func speechSynthesizer(_ s: AVSpeechSynthesizer, didFinish u: AVSpeechUtterance) {
        guard playing, let f = after else { return }
        after = nil; f()
    }

    /// 1 s of silent 16-bit mono WAV, looped at volume 0 to keep the audio session alive between clips.
    private func startSilence() {
        if silence == nil {
            let n = 8000; var d = Data()
            func u32(_ v: Int) { var x = UInt32(v).littleEndian; d.append(Data(bytes: &x, count: 4)) }
            func u16(_ v: Int) { var x = UInt16(v).littleEndian; d.append(Data(bytes: &x, count: 2)) }
            d.append("RIFF".data(using: .ascii)!); u32(36 + n * 2); d.append("WAVEfmt ".data(using: .ascii)!)
            u32(16); u16(1); u16(1); u32(8000); u32(16000); u16(2); u16(16)
            d.append("data".data(using: .ascii)!); u32(n * 2); d.append(Data(count: n * 2))
            silence = try? AVAudioPlayer(data: d); silence?.numberOfLoops = -1; silence?.volume = 0
        }
        silence?.play()
    }

    private func publish() {
        var s: [String: Any] = ["n": items.count]
        if !items.isEmpty {
            let it = items[idx]
            s.merge(["i": idx, "on": playing, "left": endAt.map { max(0, Int($0.timeIntervalSinceNow)) } ?? -1,
                     "zh": it.zh, "py": it.py, "vi": it.vi, "src": it.src]) { $1 }
            MPNowPlayingInfoCenter.default().nowPlayingInfo = [
                MPMediaItemPropertyTitle: "\(it.zh)  \(it.py)", MPMediaItemPropertyArtist: it.vi,
                MPMediaItemPropertyAlbumTitle: "Hán Ngữ 1 · \(it.src)",
                MPNowPlayingInfoPropertyPlaybackRate: playing ? 1.0 : 0.0]
        }
        let j = String(data: try! JSONSerialization.data(withJSONObject: s), encoding: .utf8)!
        onState?(j)
    }
}
