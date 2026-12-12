// ff-run <program> [argumenty…]: spustí program jako potomka a počká na něj.
// Důvod: launchd agent smí do složky Application Support/Firefox (chráněné macOS) jen přes proces, kterému je v Nastavení
// systému → Soukromí a zabezpečení → Plný přístup k disku dovoleno; potomci tohoto procesu to dědí. Skripty tak běží beze změny.
import Foundation
let args = Array(CommandLine.arguments.dropFirst())
guard let prog = args.first else { FileHandle.standardError.write("usage: ff-run <program> [args...]\n".data(using: .utf8)!); exit(64) }
var pid: pid_t = 0
let cargs: [UnsafeMutablePointer<CChar>?] = args.map { strdup($0) } + [nil]
guard posix_spawn(&pid, prog, nil, nil, cargs, environ) == 0 else { FileHandle.standardError.write("could not start \(prog)\n".data(using: .utf8)!); exit(127) }
var status: Int32 = 0
waitpid(pid, &status, 0)
exit((status & 0x7f) == 0 ? (status >> 8) & 0xff : 128 + (status & 0x7f))
