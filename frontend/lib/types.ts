export type Scalar = string | number | null;
export type Planet = Record<string,Scalar> & { pl_name:string; hostname:string|null; pl_rade:number|null; pl_insol:number|null; pl_bmasse:number|null; pl_eqt:number|null; ra:number|null; dec:number|null; sy_dist:number|null; disc_year:number|null; pl_bmassprov:string|null };
export type Feature = {name:string;candidate:boolean;screenable:boolean;s:(number|null)[];lo:number[];hi:number[];errors:boolean[]};
export type Trial = {algorithm:string;k?:number;eps?:number;clusters:number;assigned_fraction:number;smallest_cluster:number;noise_count:number;silhouette:number|null};
export type ClusterModel = {trial:Trial;stability:{mean_ari:number|null;min_ari:number|null;runs:number;ari:number[]};profiles:{cluster:number;count:number;median:Record<string,number>}[];labels:number[]};
export type ClusterData = {model_version:string;snapshot_id:string;eligible_rows:number;excluded_rows:number;catalog_rows:number;features:string[];points:{pl_name:string;pc1:number;pc2:number}[];pca:{explained_variance_ratio:number[];components:number[][]};trials:Trial[];models:Record<string,ClusterModel>;training_seconds:number};
export type Run = {run_id:string;started_at:string;finished_at:string;status:string;snapshot_id?:string;quality?:unknown;error?:string;pipeline_status?:string};
export type Bundle = {
  schema_version:number;snapshot_id:string;fetched_at:string;source:string;query:string;
  quality:{rows:number;unique_hosts:number;screenable:number;zero_insolation:number;missing:Record<string,number>};
  catalog:{columns:string[];rows:Scalar[][]};features:Feature[];
  ranking:{model_version:string;feature_names:string[];defaults:number[];v1_comparison:{pl_name:string;v1_rank:number;v1_distance:number;candidate_rank:number;rank_change:number}[];agreement:{v1_candidates:number;v2_candidates:number;common_candidates:number;spearman_score_rank_correlation:number|null;top10_overlap:number};scenario_seed:number;scenario_factors:number[][]};
  clusters:ClusterData;runs:Run[];
};
export type Rank = {name:string;score:number;coverage:number;observed_similarity:number;score_possible_max:number;partial_interval_min:number;partial_interval_max:number;error_weight_coverage:number;contributions:(number|null)[];similarities:(number|null)[];rank:number;v1_rank:number|null;best_rank:number;median_rank:number;worst_rank:number;top10_fraction:number};
