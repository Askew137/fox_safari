// blur <vstup> <výstup.jpg> <top|left|full> <velikost> <poloměr rozostření při šířce 1920> [ztmavení=0] [sytost=1]
//  full = celá tapeta rozostřená najednou; velikost = šířka výstupu v px (pozadí přes celé okno, lišty ho jen odkrývají)
//  top  = vodorovný pruh z horního okraje tapety (pro lišty nahoře)
//  left = svislý pruh z levého okraje tapety (pro postranní karty)
import Foundation
import CoreImage

let a = CommandLine.arguments
guard a.count >= 6, let input = CIImage(contentsOf: URL(fileURLWithPath: a[1])) else {
    print("Použití: blur <vstup> <výstup.jpg> <top|left|full> <velikost> <poloměr> [ztmavení] [sytost]"); exit(1)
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
// CoreImage má počátek vlevo dole: horní okraj tapety je nahoře extentu
let rect = mode == "full" ? e : mode == "left"
    ? CGRect(x: e.minX, y: e.minY, width: size, height: e.height)
    : CGRect(x: e.minX, y: e.maxY - size, width: e.width, height: size)
let strip = blurred.cropped(to: rect)
    .applyingFilter("CIColorControls", parameters: [kCIInputBrightnessKey: -dark, kCIInputSaturationKey: sat])
let out = strip.transformed(by: CGAffineTransform(translationX: -strip.extent.minX, y: -strip.extent.minY))
guard let data = CIContext().jpegRepresentation(of: out, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!,
        options: [kCGImageDestinationLossyCompressionQuality as CIImageRepresentationOption: 0.8]) else { print("chyba výstupu"); exit(1) }
try! data.write(to: URL(fileURLWithPath: a[2]))
print("OK \(mode) \(Int(out.extent.width))x\(Int(out.extent.height)), \(data.count) B")
