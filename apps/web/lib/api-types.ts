// Shapes of the model API's responses (services/api/app/schemas.py).

export type Family = "paint" | "panel" | "structural" | "glass" | "lamp" | "corrosion";
export type SizeLevel = "small" | "medium" | "large";

export type Damage = {
  id: number;
  damage_class: string;
  family: Family;
  confidence: number;
  tier: "auto" | "suggested";
  area_fraction: number;
  size_level: SizeLevel;
  /** Outlines as [x, y] points, 0..1 of the photo width and height. */
  polygons: number[][][];
};

export type Analysis = { model_version: string; width: number; height: number; damages: Damage[] };

export type Answers = {
  door_open?: boolean | null;
  visible_inside?: boolean | null;
  paint_cracked?: boolean | null;
  nail_catches?: boolean | null;
};
export type Question = keyof Answers;

export type Cost = {
  status: "estimated" | "not_available";
  currency: string;
  min: number | null;
  max: number | null;
  as_of: string | null;
  note: string | null;
};

export type Advice = {
  depth: "outside" | "inside" | "unknown";
  method: string | null;
  alternatives: string[];
  keeps_factory_paint: boolean | null;
  questions: Question[];
  notes: string[];
  sources: string[];
  cost: Cost | null;
};

export type AdviseRequest = {
  car: { make: string; model: string; year: number };
  part: string;
  side: "left" | "right" | "center";
  damages: { family: Family; size_level: SizeLevel }[];
  answers: Answers;
};

export const FAMILIES: Family[] = ["paint", "panel", "structural", "glass", "lamp", "corrosion"];
export const SIZES: SizeLevel[] = ["small", "medium", "large"];
