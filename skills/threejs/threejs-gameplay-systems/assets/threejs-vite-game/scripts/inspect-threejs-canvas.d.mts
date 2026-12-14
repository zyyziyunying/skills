export function validateCdpEndpoint(value: string): string;
export const canvasProbeOptions: { scale: 'css'; omitBackground: boolean; style: string };
export function sampleCanvasPixels(png: { data: Uint8Array }): {
  ok: boolean;
  reason: string;
  variance: number;
  colorBuckets: number;
  alphaPixels: number;
};
