"""LDR FLIP for aligned sRGB delivery proofs, using existing OpenCV and NumPy.
Adapted from NVlabs/flip 6540b718977062a930874cd054e82b866a2e8a70, src/cpp/FLIP.h.
BSD 3-Clause License

Copyright (c) 2020-2025, NVIDIA CORPORATION & AFFILIATES. All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
this list of conditions and the following disclaimer in the documentation
and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
contributors may be used to endorse or promote products derived from
this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

SPDX-FileCopyrightText: Copyright (c) 2020-2025 NVIDIA CORPORATION & AFFILIATES
SPDX-License-Identifier: BSD-3-Clause
"""
import math
import cv2
import numpy as np


def flip_map(ppd):
    """Prepare viewing filters once per comparison. PPD = pixels per visual degree."""
    if type(ppd) not in (int, float) or not math.isfinite(ppd) or ppd <= 0:
        raise ValueError('Choose a positive finite flipPpd')
    sigma = .041 * ppd
    radius = math.ceil(3*sigma)
    u = np.arange(-radius, radius+1, dtype=np.float64)
    if not sigma or sigma*sigma == 0:
        raise ValueError('Under-resolved FLIP viewing filter')
    gauss = np.exp(-.5*(u/sigma)**2)
    derivatives = []
    for k in (-u*gauss, ((u/sigma)**2-1)*gauss):
        pos, neg = k.clip(min=0).sum(), -k.clip(max=0).sum()
        if not min(pos, neg) > 0:
            raise ValueError('Under-resolved FLIP viewing filter')
        derivatives.append(k / np.where(k > 0, pos, neg))
    gauss /= gauss.sum()

    radius = math.ceil(3*math.sqrt(.04/(2*math.pi**2))*ppd)
    r2 = (np.arange(-radius, radius+1)*math.pi/ppd)**2
    ky, kx = [np.exp(-r2/b) for b in (.0047, .0053)]
    z1, z2 = [math.sqrt(a*math.sqrt(math.pi/b))*np.exp(-r2/b)
              for a, b in ((34.1, .04), (13.5, .025))]
    norm = math.hypot(z1.sum(), z2.sum())
    ky, kx, z1, z2 = ky/ky.sum(), kx/kx.sum(), z1/norm, z2/norm
    xyz = np.array([[10135552,8788810,4435075],[2613072,8788810,887015],
                    [1425312,8788810,70074185]], dtype=np.float64)
    xyz /= np.array([24577794,12288897,73733382])[:,None]
    xyz *= np.array([1.052156925,1.,.918357670])[:,None]
    rgb = np.linalg.inv(xyz).astype(np.float32)
    xyz = xyz.astype(np.float32)
    lut = np.arange(256, dtype=np.float32)/255
    lut = np.where(lut <= .04045, lut/12.92, ((lut+.055)/1.055)**2.4)

    def sep(src, x, y):
        return cv2.sepFilter2D(src, -1, x, y, borderType=cv2.BORDER_REPLICATE)

    def hunt(linear):
        values = cv2.transform(linear, xyz)
        d = 6/29
        x,y,z = cv2.split(np.where(values>d**3, np.cbrt(values), values/(3*d*d)+4/29))
        light = 116*y-16
        return light, 5*light*(x-y), 2*light*(y-z)

    def describe(pixels):
        x,y,z = cv2.split(cv2.transform(lut[pixels], xyz))
        features = [np.hypot(sep(y,k,gauss), sep(y,gauss,k)) for k in derivatives]
        filtered = sep(y,ky,ky)
        opponent = y-z
        linear = cv2.transform(cv2.merge((filtered+sep(x-y,kx,kx), filtered,
                               filtered-sep(opponent,z1,z1)-sep(opponent,z2,z2))), rgb)
        return hunt(linear.clip(0,1)), features

    def hyab(a, b):
        return (np.abs(a[0]-b[0])+np.hypot(a[1]-b[1],a[2]-b[2]))**.7

    green, blue = [hunt(np.array([[c]],np.float32)) for c in ((0,1,0),(0,0,1))]
    scale = hyab(green,blue).item()

    def difference(a,b):
        if a.shape != b.shape or a.ndim != 3 or a.shape[-1]!=3 or a.dtype!=np.uint8 or b.dtype!=np.uint8:
            raise ValueError('Use aligned RGB8 proofs')
        ca, fa = describe(a)
        cb, fb = describe(b)
        distance = hyab(ca,cb)/scale
        color = np.where(distance < .4, distance*(.95/.4), .95+(distance-.4)*(.05/.6))
        feature = np.sqrt(np.maximum(np.abs(fa[0]-fb[0]),np.abs(fa[1]-fb[1]))/math.sqrt(2))
        return color.clip(0,1)**(1-feature.clip(0,1))
    return difference
