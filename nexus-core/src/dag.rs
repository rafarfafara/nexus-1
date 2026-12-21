//! Validador y analizador topológico de CausalDAG (Rust, sin serde).
//! Recibe arrays planos: event_ids, years, edges_from (parent), edges_to (child).
//!
//! Códigos de retorno:
//!   0  ok
//!  -1  ciclo (índice en out_error_node)
//!  -2  violación temporal: years[parent] > years[child] (índice del hijo)
//!  -3  argumentos inválidos (longitudes inconsistentes o índices fuera de rango)
//!
//! Semántica temporal: no estricta (`years[parent] <= years[child]`), porque dos
//! eventos del mismo año pueden tener una arista causal dentro del mismo tick.
//! `event_ids` se valida (debe tener al menos `n_nodes` entradas) para que la
//! firma documente explícitamente el mapeo nodo -> event_id.
//!
//! Implementación con CSR plana (sin Vec<Vec>) para correr en menos de 2 ms.

pub const WHITE: u8 = 0;
pub const GRAY: u8 = 1;
pub const BLACK: u8 = 2;

#[derive(Clone, Debug, PartialEq)]
pub struct DagAnalysis {
    pub out_degree: Vec<f64>,
    pub max_depth: Vec<f64>,
    pub centrality: Vec<f64>,
    pub topo: Vec<usize>,
}

/// Analiza un DAG. Devuelve Err((codigo, indice_nodo)) si hay argumentos
/// inválidos, ciclo o violación temporal.
pub fn analyze(
    event_ids: &[u64],
    years: &[i64],
    edges_from: &[usize],
    edges_to: &[usize],
    n_nodes: usize,
) -> Result<DagAnalysis, (i32, usize)> {
    // 0) Validación explícita de argumentos (issue #12): nada de truncados silenciosos.
    if event_ids.len() < n_nodes || years.len() < n_nodes {
        return Err((-3, 0));
    }
    if edges_from.len() != edges_to.len() {
        return Err((-3, 0));
    }
    let n_edges = edges_from.len();

    // 1) Construir CSR: offsets (n+1) + adj (n_edges), sin allocations por nodo.
    let mut offsets = vec![0usize; n_nodes + 1];
    for i in 0..n_edges {
        let u = edges_from[i];
        let v = edges_to[i];
        if u >= n_nodes || v >= n_nodes {
            return Err((-3, if u >= n_nodes { u } else { v }));
        }
        offsets[u + 1] += 1;
    }
    for i in 0..n_nodes {
        offsets[i + 1] += offsets[i];
    }
    let mut cursor = offsets[..n_nodes].to_vec();
    let mut adj = vec![0usize; n_edges];
    for i in 0..n_edges {
        let u = edges_from[i];
        let v = edges_to[i];
        adj[cursor[u]] = v;
        cursor[u] += 1;
    }

    // 2) DFS iterativo con 3 estados (0 blanco, 1 gris en stack, 2 negro).
    let mut color = vec![WHITE; n_nodes];
    let mut finish_order = Vec::with_capacity(n_nodes);
    let mut stack_node: Vec<usize> = Vec::with_capacity(n_nodes);
    let mut stack_edge: Vec<usize> = Vec::with_capacity(n_nodes);
    for start in 0..n_nodes {
        if color[start] != WHITE {
            continue;
        }
        color[start] = GRAY;
        stack_node.push(start);
        stack_edge.push(offsets[start]);
        while let Some(&u) = stack_node.last() {
            let ei = *stack_edge.last().unwrap();
            if ei < offsets[u + 1] {
                let v = adj[ei];
                *stack_edge.last_mut().unwrap() = ei + 1;
                match color[v] {
                    WHITE => {
                        color[v] = GRAY;
                        stack_node.push(v);
                        stack_edge.push(offsets[v]);
                    }
                    GRAY => {
                        // Arista de retroceso: v está en el stack actual (nodo cíclico).
                        return Err((-1, v));
                    }
                    _ => {}
                }
            } else {
                color[u] = BLACK;
                finish_order.push(u);
                stack_node.pop();
                stack_edge.pop();
            }
        }
    }

    // 3) Anterioridad temporal no estricta: years[parent] <= years[child].
    //    (Eventos del mismo año pueden encadenarse; solo padre más nuevo es error.)
    for i in 0..n_edges {
        let u = edges_from[i];
        let v = edges_to[i];
        if years[u] > years[v] {
            return Err((-2, v));
        }
    }

    // 4) Orden topológico (finish order invertido) y longest path a descendientes.
    let mut topo = finish_order;
    topo.reverse();
    let mut max_depth = vec![0.0f64; n_nodes];
    for &u in topo.iter().rev() {
        let start = offsets[u];
        let end = offsets[u + 1];
        if start < end {
            let mut best = 0.0f64;
            for idx in start..end {
                let d = max_depth[adj[idx]];
                if d > best {
                    best = d;
                }
            }
            max_depth[u] = best + 1.0;
        }
    }
    let mut out_degree = vec![0.0f64; n_nodes];
    let mut centrality = vec![0.0f64; n_nodes];
    for u in 0..n_nodes {
        let d = (offsets[u + 1] - offsets[u]) as f64;
        out_degree[u] = d;
        // score combinado: out-degree causal + profundidad máxima de cascada
        centrality[u] = d + max_depth[u];
    }
    Ok(DagAnalysis { out_degree, max_depth, centrality, topo })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn same_year_edges_are_allowed() {
        let ids = [1u64, 2, 3];
        let years = [0i64, 5, 5];
        let res = analyze(&ids, &years, &[0, 1], &[1, 2], 3).unwrap();
        assert_eq!(res.centrality, vec![3.0, 2.0, 0.0]);
        assert_eq!(res.max_depth, vec![2.0, 1.0, 0.0]);
    }

    #[test]
    fn parent_with_later_year_is_temporal_error() {
        let ids = [1u64, 2, 3];
        let years = [0i64, 5, 1];
        assert_eq!(analyze(&ids, &years, &[1], &[2], 3), Err((-2, 2)));
    }

    #[test]
    fn mismatched_edge_arrays_are_rejected() {
        let ids = [1u64, 2, 3];
        let years = [0i64, 1, 2];
        assert_eq!(analyze(&ids, &years, &[0, 1], &[1], 3), Err((-3, 0)));
        assert_eq!(analyze(&ids, &years, &[0], &[1, 2], 3), Err((-3, 0)));
    }

    #[test]
    fn short_event_ids_are_rejected() {
        let ids = [1u64, 2];
        let years = [0i64, 1, 2];
        assert_eq!(analyze(&ids, &years, &[0], &[1], 3), Err((-3, 0)));
    }

    #[test]
    fn cycle_is_detected() {
        let ids = [1u64, 2, 3];
        let years = [0i64, 0, 0];
        let err = analyze(&ids, &years, &[0, 1, 2], &[1, 2, 0], 3).unwrap_err();
        assert_eq!(err.0, -1);
        assert!(err.1 < 3);
    }
}
