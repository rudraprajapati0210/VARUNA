export const satelliteDetail = {
  url: 'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2024_3857/default/g/{z}/{y}/{x}.jpg',
  maximumLevel: 15,
  switchHeight: 3_500_000,
  credit: '<a href="https://cloudless.eox.at/" target="_blank" rel="noopener noreferrer">EOxCloudless</a> by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2024) · <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-NC-SA 4.0</a>',
} as const

export function shouldShowDetailedImagery(enabled:boolean,cameraHeight:number) {
  return enabled && Number.isFinite(cameraHeight) && cameraHeight <= satelliteDetail.switchHeight
}
