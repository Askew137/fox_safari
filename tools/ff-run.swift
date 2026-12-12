// ff-run <program> [args...]: starts the program as a child process and waits for it.
// Why: a launchd agent may enter the Firefox profile folder (protected by macOS) only through a process that is allowed in
// System Settings > Privacy & Security > Full Disk Access; children of that process inherit the permission. Scripts run unchanged.
import Foundation
let args = Array(CommandLine.arguments.dropFirst())
guard let prog = args.first else { FileHandle.standardError.write("usage: ff-run <program> [args...]\n".data(using: .utf8)!); exit(64) }
var pid: pid_t = 0
let cargs: [UnsafeMutablePointer<CChar>?] = args.map { strdup($0) } + [nil]
guard posix_spawn(&pid, prog, nil, nil, cargs, environ) == 0 else { FileHandle.standardError.write("could not start \(prog)\n".data(using: .utf8)!); exit(127) }
var status: Int32 = 0
waitpid(pid, &status, 0)
exit((status & 0x7f) == 0 ? (status >> 8) & 0xff : 128 + (status & 0x7f))
