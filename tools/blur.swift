// blur <input> <output.jpg> <top|left|full> <size> <blur radius at 1920 px width> [darken=0] [saturation=1]
//  full = the whole wallpaper blurred at once; size = output width in px (a background over the whole window, the toolbars only reveal it)
//  top  = a horizontal strip from the top edge of the wallpaper (for toolbars at the top)
//  left = a vertical strip from the left edge of the wallpaper (for sidebar tabs)
import Foundation
import CoreImage

let a = CommandLine.arguments
guard a.count >= 6, let input = CIImage(contentsOf: URL(fileURLWithPath: a[1])) else {
    print("Usage: blur <input> <output.jpg> <top|left|full> <size> <radius> [darken] [saturation]"); exit(1)
}
let mode = a[3]
let size = CGFloat(Double(a[4])!)
let radius = mode == "full" ? Double(a[5])! * Double(size) / 1920 : Double(a[5])!
let dark = a.count > 6 ? Double(a[6])! : 0, sat = a.count > 7 ? Double(a[7])! : 1

let scale = (mode == "full" ? size : 1920) / input.extent.width
let img = input.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
let e = img.extent
let blurred = img.clampedToExtent()
    .applyingFilter("CIGaussianBlur", parameters: [kCIInputRadiusKey: radius])
    .cropped(to: e)
// CoreImage has its origin at the bottom left: the top edge of the wallpaper is at the top of the extent
let rect = mode == "full" ? e : mode == "left"
    ? CGRect(x: e.minX, y: e.minY, width: size, height: e.height)
    : CGRect(x: e.minX, y: e.maxY - size, width: e.width, height: size)
let strip = blurred.cropped(to: rect)
    .applyingFilter("CIColorControls", parameters: [kCIInputBrightnessKey: -dark, kCIInputSaturationKey: sat])
let out = strip.transformed(by: CGAffineTransform(translationX: -strip.extent.minX, y: -strip.extent.minY))
guard let data = CIContext().jpegRepresentation(of: out, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!,
        options: [kCGImageDestinationLossyCompressionQuality as CIImageRepresentationOption: 0.8]) else { print("output error"); exit(1) }
try! data.write(to: URL(fileURLWithPath: a[2]))
print("OK \(mode) \(Int(out.extent.width))x\(Int(out.extent.height)), \(data.count) B")
