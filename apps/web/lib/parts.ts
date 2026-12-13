// The parts the user can pick: the 3D panel id (if the car model has that panel),
// the part name the API knows (config/parts.yaml) and the side of the car.
// Left is the driver's side in Egypt.

export type Side = "left" | "right" | "center";
export type PartPick = { key: string; api: string; side: Side; mesh: number };

/** Panel ids painted into the 3D car (see components/Car3D.tsx). 0 = no panel. */
export const MESH = { fdl: 1, fdr: 2, rdl: 3, rdr: 4, ffl: 5, ffr: 6, rql: 7, rqr: 8, hood: 9, roof: 10, fb: 11, rb: 12, trunk: 13, ml: 14, mr: 15 } as const;

export const PARTS: PartPick[] = [
  { key: "fdl", api: "front_door", side: "left", mesh: MESH.fdl },
  { key: "rdl", api: "rear_door", side: "left", mesh: MESH.rdl },
  { key: "ffl", api: "front_fender", side: "left", mesh: MESH.ffl },
  { key: "rql", api: "rear_quarter_panel", side: "left", mesh: MESH.rql },
  { key: "ml", api: "mirror", side: "left", mesh: MESH.ml },
  { key: "hood", api: "hood", side: "center", mesh: MESH.hood },
  { key: "fb", api: "front_bumper", side: "center", mesh: MESH.fb },
  { key: "roof", api: "roof", side: "center", mesh: MESH.roof },
  { key: "trunk", api: "trunk", side: "center", mesh: MESH.trunk },
  { key: "rb", api: "rear_bumper", side: "center", mesh: MESH.rb },
  { key: "fdr", api: "front_door", side: "right", mesh: MESH.fdr },
  { key: "rdr", api: "rear_door", side: "right", mesh: MESH.rdr },
  { key: "ffr", api: "front_fender", side: "right", mesh: MESH.ffr },
  { key: "rqr", api: "rear_quarter_panel", side: "right", mesh: MESH.rqr },
  { key: "mr", api: "mirror", side: "right", mesh: MESH.mr },
  // Parts the 3D car does not split out: picked from the list only.
  { key: "hll", api: "headlight", side: "left", mesh: 0 },
  { key: "hlr", api: "headlight", side: "right", mesh: 0 },
  { key: "tll", api: "tail_light", side: "left", mesh: 0 },
  { key: "tlr", api: "tail_light", side: "right", mesh: 0 },
  { key: "ws", api: "windshield", side: "center", mesh: 0 },
  { key: "rw", api: "rear_window", side: "center", mesh: 0 },
  { key: "swl", api: "side_window", side: "left", mesh: 0 },
  { key: "swr", api: "side_window", side: "right", mesh: 0 },
  { key: "rkl", api: "rocker_panel", side: "left", mesh: 0 },
  { key: "rkr", api: "rocker_panel", side: "right", mesh: 0 },
];

export const partByKey = (k: string | null | undefined) => PARTS.find((p) => p.key === k);
export const partByMesh = (id: number) => PARTS.find((p) => p.mesh === id);
