import { asset } from "./asset";
import { KTX2Loader } from "three/addons/loaders/KTX2Loader.js";
import * as THREE from "three";
import { useLoader, useThree } from "@react-three/fiber";
import { useEffect, useMemo } from "react";

export const useKTX2Texture = (
  textureUrl,
  transparent = true,
  alphaTestValue = 0.6,
  side = "front"
) => {
  const { gl } = useThree();

  const isPng = textureUrl.endsWith(".png");
  const texture = useLoader(isPng ? THREE.TextureLoader : KTX2Loader, textureUrl, (loader) => {
    if (isPng) return;
    loader.setTranscoderPath(asset("basis/"));
    loader.detectSupport(gl);
  });
  if (isPng && texture.flipY) {
    texture.flipY = false;
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.needsUpdate = true;
  }

  useEffect(() => {
    if (texture) {
      gl.initTexture(texture);
    }
  }, [gl, texture]);

  const material = useMemo(() => {
    if (!texture) return null;

    return new THREE.MeshBasicMaterial({
      map: texture,
      transparent,
      alphaTest: alphaTestValue,
      side: side === "front" ? THREE.FrontSide : THREE.DoubleSide,
    });
  }, [texture, transparent, alphaTestValue]);

  return material;
};

useKTX2Texture.preload = (url) =>
  url.endsWith(".png") ? useLoader.preload(THREE.TextureLoader, url) : useLoader.preload(KTX2Loader, url, (loader) => {
    loader.setTranscoderPath(asset("basis/"));
  });
