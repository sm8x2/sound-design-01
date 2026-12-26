// Reads WAV paths on stdin, prints one JSON line per file: what macOS hears in it (on this Mac, nothing is uploaded).
// Build: swiftc -O classify.swift -o <tmp>/classify
import AVFoundation
import Foundation
import SoundAnalysis

final class Obs: NSObject, SNResultsObserving {
    var maxC: [String: Double] = [:], sum: [String: Double] = [:], n = 0
    func request(_ r: SNRequest, didProduce result: SNResult) {
        guard let c = result as? SNClassificationResult else { return }
        n += 1
        for k in c.classifications where k.confidence > 0.02 {
            maxC[k.identifier] = max(maxC[k.identifier] ?? 0, k.confidence)
            sum[k.identifier, default: 0] += k.confidence
        }
    }
}
let paths = AnySequence { AnyIterator { readLine() } }.map { $0 }
let lock = NSLock()
DispatchQueue.concurrentPerform(iterations: paths.count) { i in
    autoreleasepool {
        var top: [[Any]] = []
        let o = Obs()
        do {
            let a = try SNAudioFileAnalyzer(url: URL(fileURLWithPath: paths[i]))
            let r = try SNClassifySoundRequest(classifierIdentifier: .version1)
            r.windowDuration = CMTimeMakeWithSeconds(1.0, preferredTimescale: 16000)
            r.overlapFactor = 0.5
            try a.add(r, withObserver: o)
            a.analyze()
            let n = Double(max(o.n, 1))
            top = o.maxC.map { ($0.key, 0.6 * $0.value + 0.4 * (o.sum[$0.key]! / n)) }
                .sorted { $0.1 > $1.1 }.prefix(6).filter { $0.1 > 0.05 }.map { [$0.0, (($0.1 * 100).rounded() / 100)] }
        } catch {}
        let d = try! JSONSerialization.data(withJSONObject: ["path": paths[i], "windows": o.n, "heard": top])
        lock.lock(); FileHandle.standardOutput.write(d + Data("\n".utf8)); lock.unlock()
    }
}
