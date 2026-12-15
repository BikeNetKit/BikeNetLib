import pytest
from pandas.testing import assert_frame_equal
import pickle

import networkx as nx
import osmnx as ox
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Point

from bikenetlib.utils import (
    add_point_data_to_net,
    add_trip_data_to_net,
    get_principal_bearing,
    weight_distances,
    route_nodepairs,
    nodelist_to_edgetuples,
    node_to_edge_attributes
)


# get_principal_bearing
@pytest.fixture
def validation_osm_network():
    """Acquire:
    >>> g=ox.graph_from_point((55.658328, 12.589548), 250)
    >>> ox.io.save_graph_geopackage(g, "osm_network.gpkg")
    """
    osm_network_nodes = gpd.read_file(
        "./tests/test_data/osm_network.gpkg", layer="nodes"
    ).set_index("osmid")
    osm_network_edges = gpd.read_file(
        "./tests/test_data/osm_network.gpkg", layer="edges"
    ).set_index(["u", "v", "key"])
    osm_network = ox.convert.graph_from_gdfs(osm_network_nodes, osm_network_edges)
    return osm_network

def test_get_principal_bearing(validation_osm_network):
    assert get_principal_bearing(validation_osm_network) == 10.0

    # Now drop bearings. They should be re-added by the function.
    for _, _, d in validation_osm_network.edges(data=True):
        if 'bearing' in d:
            del d["bearing"]
    assert get_principal_bearing(validation_osm_network) == 10.0



# add_point_data_to_net
@pytest.fixture
def routed_edges_crashes():
    # Nodes of the graph
    A = (800,1800)
    B = (1300,2000)
    C = (1800,1800)
    D = (900,1400)
    E = (1300,1300)
    F = (1800,1200)
    G = (800,800)
    H = (1300,800)

    # Auxiliary nodes
    Z = (1150,1100)

    g = {
        'geometry': [
            LineString([A,B]),
            LineString([A,D]),
            LineString([B,C]),
            LineString([B,E]),
            LineString([C,F]),
            LineString([D,E]),
            LineString([D,G]),
            LineString([E,F]),
            LineString([E,Z,H]),
            LineString([F,H]),
            LineString([G,H])
        ]
    }
    graph = gpd.GeoDataFrame(g, geometry="geometry", crs = "EPSG:3857")
    return graph

@pytest.fixture
def crashes_data():
    # Points from crashes data          In ESPG:3857
    I = Point(0.0089832,0.0080848)      # (1000,900)
    J = Point(0.0125764,0.014373)       # (1400,1600)
    K = Point(0.0080848,0.0134747)      # (900,1500)
    L = Point(0.0071865,0.0116781)      # (800,1300)
    M = Point(0.0062882,0.0134747)      # (700,1500)
    N = Point(0.0098815,0.0134747)      # (1100,1500)
    O = Point(0.0161697,0.0026949)      # (1800,300)
    P = Point(0.014373,0.0116781)       # (1600,1300)
    Q = Point(0.0071865,0.0089832)      # (800,1000)
    R = Point(0.0098815,0.0098815)      # (1100,1100)
    S = Point(0.014373,0.0215596)       # (1600,2400)
    T = Point(0.017068,0.0152714)       # (1900,1700)
    U = Point(0.0107798,0.0062882)      # (1200,700)
    V = Point(0.0089832,0.0161697)      # (1000,1800)
    W = Point(0.0161697,0.0098815)      # (1800,1100)

    c = {
        'geometry': [I,J,K,L,M,N,O,P,Q,R,S,T,U,V,W],
        'num': [1,1,2,3,1,1,1,3,5,1,1,1,1,2,1]
    }
    crashes = gpd.GeoDataFrame(c, geometry="geometry", crs = "EPSG:4326")
    return crashes

@pytest.fixture
def routed_edges_with_crashes_data():
    # Nodes of the graph
    A = (800,1800)
    B = (1300,2000)
    C = (1800,1800)
    D = (900,1400)
    E = (1300,1300)
    F = (1800,1200)
    G = (800,800)
    H = (1300,800)

    # Auxiliary nodes
    Z = (1150,1100)

    g = {
        'num_points': [
            2,  #[A,B]
            3,  #[A,D]
            1,  #[B,C]
            1,  #[B,E]
            1,  #[C,F]
            1,  #[D,E]
            8,  #[D,G]
            3,  #[E,F]
            1,  #[E,Z,H]
            1,  #[F,H]
            2,  #[G,H]
        ],
        'geometry': [
            LineString([A,B]),
            LineString([A,D]),
            LineString([B,C]),
            LineString([B,E]),
            LineString([C,F]),
            LineString([D,E]),
            LineString([D,G]),
            LineString([E,F]),
            LineString([E,Z,H]),
            LineString([F,H]),
            LineString([G,H]),
        ]
    }
    graph = gpd.GeoDataFrame(g, geometry="geometry", crs = "EPSG:3857")
    return graph

def test_add_point_data_to_net_case_success_simple(routed_edges_crashes, crashes_data, routed_edges_with_crashes_data):
    assert_frame_equal(
        add_point_data_to_net(crashes_data, routed_edges_crashes),
        routed_edges_with_crashes_data,
        check_dtype=False
    )

@pytest.fixture
def turin_routed_edges_crashes():
    g = gpd.read_file("./tests/test_data/turin_edges_gdf.gpkg")
    return g

@pytest.fixture
def turin_accidents_data():
    c = gpd.read_file("./tests/test_data/turin_crashes.gpkg")
    return c

@pytest.fixture
def turin_routed_edges_with_crashes_data():
    g = gpd.read_file("./tests/test_data/turin_edges_gdf_with_crashes.gpkg")
    return g

def test_add_point_data_to_net_case_success_turin(turin_accidents_data, turin_routed_edges_crashes, turin_routed_edges_with_crashes_data):
    result = add_point_data_to_net(turin_accidents_data, turin_routed_edges_crashes)

    diff_mask = result['num_points'] != turin_routed_edges_with_crashes_data['num_points']
    if diff_mask.any():
        print("\n\nDifferences found:")
        print(result.loc[diff_mask, ['num_points']])
        print("\nExpected:")
        print(turin_routed_edges_with_crashes_data.loc[diff_mask, ['num_points']])
    
    assert_frame_equal(
        add_point_data_to_net(turin_accidents_data, turin_routed_edges_crashes),
        turin_routed_edges_with_crashes_data,
        check_dtype=False
    )


# add_trip_data_to_net
@pytest.fixture
def triangulation_graph_trips():
    # Nodes of the graph
    A = (800,1800)
    B = (1300,2000)
    C = (1800,1800)
    D = (900,1400)
    E = (1300,1300)
    F = (1800,1200)
    G = (800,800)
    H = (1300,800)

    # Auxiliary nodes
    Z = (1150,1100)

    nodes = {
        'A': {'x': 800, 'y': 1800},
        'B': {'x': 1300, 'y': 2000},
        'C': {'x': 1800, 'y': 1800},
        'D': {'x': 900, 'y': 1400},
        'E': {'x': 1300, 'y': 1300},
        'F': {'x': 1800, 'y': 1200},
        'G': {'x': 800, 'y': 800},
        'H': {'x': 1300, 'y': 800}
    }

    AB = LineString([A, B])
    AD = LineString([A, D])
    BC = LineString([B, C])
    BE = LineString([B, E])
    CF = LineString([C, F])
    DE = LineString([D, E])
    DG = LineString([D, G])
    EF = LineString([E, F])
    EH = LineString([E, Z, H])
    FH = LineString([F, H])
    GH = LineString([G, H])

    edges = {
        ('A','B'): {'distance': AB.length, 'geometry': AB},
        ('A','D'): {'distance': AD.length, 'geometry': AD},
        ('B','C'): {'distance': BC.length, 'geometry': BC},
        ('B','E'): {'distance': BE.length, 'geometry': BE},
        ('C','F'): {'distance': CF.length, 'geometry': CF},
        ('D','E'): {'distance': DE.length, 'geometry': DE},
        ('D','G'): {'distance': DG.length, 'geometry': DG},
        ('E','F'): {'distance': EF.length, 'geometry': EF},
        ('E','H'): {'distance': EH.length, 'geometry': EH},
        ('F','H'): {'distance': FH.length, 'geometry': FH},
        ('G','H'): {'distance': GH.length, 'geometry': GH}
    }

    graph = nx.Graph()
    graph.add_nodes_from(nodes.keys())
    nx.set_node_attributes(graph, nodes)

    graph.add_edges_from(edges.keys())
    nx.set_edge_attributes(graph, edges)

    graph.graph["crs"] = '3857'
    return graph

@pytest.fixture
def trips_data():
    # Points from crashes data          In ESPG:3857
    D5 = Point(0.0089832,0.0080848)      # (1000,900)
    D6 = Point(0.0125764,0.014373)       # (1400,1600)
    O2 = Point(0.0080848,0.0134747)      # (900,1500)
    D2 = Point(0.0071865,0.0116781)      # (800,1300)
    D3 = Point(0.0062882,0.0134747)      # (700,1500)
    O4 = Point(0.0098815,0.0134747)      # (1100,1500)
    #O = Point(0.0161697,0.0026949)      # (1800,300)
    O3 = Point(0.014373,0.0116781)       # (1600,1300)
    O6 = Point(0.0071865,0.0089832)      # (800,1000)
    O5 = Point(0.0098815,0.0098815)      # (1100,1100)
    O0 = Point(0.014373,0.0215596)       # (1600,2400)
    D0 = Point(0.017068,0.0152714)       # (1900,1700)
    D4 = Point(0.0107798,0.0062882)      # (1200,700)
    D1 = Point(0.0089832,0.0161697)      # (1000,1800)
    O1 = Point(0.0161697,0.0098815)      # (1800,1100)
        

    t = {
        'o_lat': [O0.y, O1.y, O2.y, O3.y, O4.y, O5.y, O6.y],
        'o_lon': [O0.x, O1.x, O2.x, O3.x, O4.x, O5.x, O6.x],
        'd_lat': [D0.y, D1.y, D2.y, D3.y, D4.y, D5.y, D6.y],
        'd_lon': [D0.x, D1.x, D2.x, D3.x, D4.x, D5.x, D6.x],
        'num': [1, 1, 1, 2, 1, 1, 1]
    }

    trips = pd.DataFrame(t)
    return trips

@pytest.fixture
def triangulation_graph_with_trips_data():
    # Nodes of the graph
    A = (800,1800)
    B = (1300,2000)
    C = (1800,1800)
    D = (900,1400)
    E = (1300,1300)
    F = (1800,1200)
    G = (800,800)
    H = (1300,800)

    # Auxiliary nodes
    Z = (1150,1100)

    nodes = {
        'A': {'x': 800, 'y': 1800},
        'B': {'x': 1300, 'y': 2000},
        'C': {'x': 1800, 'y': 1800},
        'D': {'x': 900, 'y': 1400},
        'E': {'x': 1300, 'y': 1300},
        'F': {'x': 1800, 'y': 1200},
        'G': {'x': 800, 'y': 800},
        'H': {'x': 1300, 'y': 800}
    }

    AB = LineString([A, B])
    AD = LineString([A, D])
    BC = LineString([B, C])
    BE = LineString([B, E])
    CF = LineString([C, F])
    DE = LineString([D, E])
    DG = LineString([D, G])
    EF = LineString([E, F])
    EH = LineString([E, Z, H])
    FH = LineString([F, H])
    GH = LineString([G, H])

    edges = {
        ('A','B'): {'distance': AB.length, 'geometry': AB, 'num_trips': 0},
        ('A','D'): {'distance': AD.length, 'geometry': AD, 'num_trips': 1},
        ('B','C'): {'distance': BC.length, 'geometry': BC, 'num_trips': 0},
        ('B','E'): {'distance': BE.length, 'geometry': BE, 'num_trips': 0},
        ('C','F'): {'distance': CF.length, 'geometry': CF, 'num_trips': 0},
        ('D','E'): {'distance': DE.length, 'geometry': DE, 'num_trips': 6},
        ('D','G'): {'distance': DG.length, 'geometry': DG, 'num_trips': 2},
        ('E','F'): {'distance': EF.length, 'geometry': EF, 'num_trips': 3},
        ('E','H'): {'distance': EH.length, 'geometry': EH, 'num_trips': 1},
        ('F','H'): {'distance': FH.length, 'geometry': FH, 'num_trips': 0},
        ('G','H'): {'distance': GH.length, 'geometry': GH, 'num_trips': 0}
    }

    graph = nx.Graph()
    graph.add_nodes_from(nodes.keys())
    nx.set_node_attributes(graph, nodes)

    graph.add_edges_from(edges.keys())
    nx.set_edge_attributes(graph, edges)

    graph.graph["crs"] = '3857'
    return graph

def test_add_trip_data_to_net_case_success_simple(trips_data, triangulation_graph_trips, triangulation_graph_with_trips_data):
    result = add_trip_data_to_net(
                trips_data, 
                triangulation_graph_trips,
            )
    expected = triangulation_graph_with_trips_data
    assert result.nodes == expected.nodes, "Nodes are not the same"
    assert result.adj == expected.adj, "Edges are not the same"
    assert result.graph == expected.graph, "Graphs are not the same"


@pytest.fixture
def turin_triangulation_graph_trips():
    nodes = pd.read_csv("./tests/test_data/turin_triangulation_nodes_trips.csv", sep = ";", index_col='osmid').to_dict(orient='index')

    edges_gdf = gpd.read_file("./tests/test_data/turin_triangulation_edges_trips.gpkg")
    edges_gdf = edges_gdf.set_index(['u', 'v'])
    edges = edges_gdf.to_dict(orient='index')

    graph_att = pd.read_csv("./tests/test_data/turin_triangulation_graph_trips.csv").loc[0,:].to_dict()

    graph = nx.Graph()
    graph.add_nodes_from(nodes.keys())
    nx.set_node_attributes(graph, nodes)

    graph.add_edges_from(edges.keys())
    nx.set_edge_attributes(graph, edges)

    graph.graph = graph_att
    return graph

@pytest.fixture
def turin_trips_data():
    t = pd.read_csv("./tests/test_data/turin_trips.csv")
    return t

@pytest.fixture
def turin_triangulation_graph_with_trips_data():
    nodes = pd.read_csv("./tests/test_data/turin_triangulation_nodes_with_trips.csv", sep = ";", index_col='osmid').to_dict(orient='index')

    edges_gdf = gpd.read_file("./tests/test_data/turin_triangulation_edges_with_trips.gpkg")
    edges_gdf = edges_gdf.set_index(['u', 'v'])
    edges = edges_gdf.to_dict(orient='index')

    graph_att = pd.read_csv("./tests/test_data/turin_triangulation_graph_with_trips.csv").loc[0,:].to_dict()

    graph = nx.Graph()
    graph.add_nodes_from(nodes.keys())
    nx.set_node_attributes(graph, nodes)

    graph.add_edges_from(edges.keys())
    nx.set_edge_attributes(graph, edges)

    graph.graph = graph_att
    return graph

def test_add_trip_data_to_net_case_success_turin(turin_trips_data, turin_triangulation_graph_trips, turin_triangulation_graph_with_trips_data):
    result = add_trip_data_to_net(
                turin_trips_data, 
                turin_triangulation_graph_trips,
            )
    expected = turin_triangulation_graph_with_trips_data
    assert result.nodes == expected.nodes, "Nodes are not the same"
    assert result.adj == expected.adj, "Edges are not the same"
    assert result.graph == expected.graph, "Graphs are not the same"


# weight_distances
@pytest.fixture
def turin_B():
    B = pickle.load(open('./tests/test_data/turin_B.pickle', 'rb'))
    return B

@pytest.fixture
def turin_d_points():
    d = pickle.load(open('./tests/test_data/turin_d_points.pickle', 'rb'))
    return d

@pytest.fixture
def turin_d_trips():
    d = pickle.load(open('./tests/test_data/turin_d_trips.pickle', 'rb'))
    return d

def test_weight_distances(turin_B, turin_d_points, turin_d_trips):
    assert turin_d_points == weight_distances(turin_B, "num_points")
    assert turin_d_trips == weight_distances(turin_B, "num_trips")

@pytest.fixture
def graph():
    G = nx.Graph()
    G.add_weighted_edges_from([(1, 2, 1), (2, 3, 2), (3, 4, 3), (1, 4, 10)])

    return G

@pytest.fixture
def edges():
    index = pd.MultiIndex.from_tuples([(1, 2), (2, 3), (3, 4), (1, 4)],names=["u", "v"])

    gdf = gpd.GeoDataFrame({"geometry": [LineString([(0, 0), (1, 0)]),LineString([(1, 0), (2, 0)]),LineString([(2, 0), (3, 0)]),LineString([(0, 0), (3, 0)])]},index=index,crs="EPSG:32632")
    return gdf


@pytest.fixture
def nodepairs():
    return pd.DataFrame({
        "source": [1, 1, 2],
        "target": [4, 3, 4],
    })

def test_route_nodepairs(graph, edges):
    # Test shortest paths and path edges
    nodepairs = pd.DataFrame({"source": [1, 1, 2], "target": [4, 3, 4]})

    result = route_nodepairs(nodepairs.copy(), edges, graph)
    assert result["path_nodes"].tolist() == [[1, 2, 3, 4], [1, 2, 3], [2, 3, 4]]
    assert result["path_edges"].tolist() == [[(1, 2), (2, 3), (3, 4)],[(1, 2), (2, 3)],[(2, 3), (3, 4)]]

    # Test returned DataFrame
    assert isinstance(result, pd.DataFrame)
    assert "source" in result.columns
    assert "target" in result.columns
    assert "path_nodes" in result.columns
    assert "path_edges" in result.columns
    assert len(result) == len(nodepairs)

    # Test custom weight
    graph[1][4]["distance"] = 1
    graph[1][2]["distance"] = 10
    graph[2][3]["distance"] = 10
    graph[3][4]["distance"] = 10

    result = route_nodepairs(nodepairs.copy(), edges, graph, weight="distance")
    assert result["path_nodes"].iloc[0] == [1, 4]

    # Test disconnected nodes
    disconnected_graph = graph.copy()
    disconnected_graph.remove_edge(1, 4)
    disconnected_graph.remove_edge(2, 3)
    disconnected_graph.remove_edge(3, 4)

    disconnected_pairs = pd.DataFrame({"source": [1],"target": [4]})
    with pytest.raises(nx.NetworkXNoPath):
        route_nodepairs(disconnected_pairs, edges, disconnected_graph)


def test_nodelist_to_edgetuples(edges):
    # Test forward edge direction
    result = nodelist_to_edgetuples(edges, [1, 2, 3, 4])
    assert result == [(1, 2), (2, 3), (3, 4)]

    # Test reverse edge direction
    result = nodelist_to_edgetuples(edges, [4, 3, 2, 1])
    assert result == [(3, 4), (2, 3), (1, 2)]

    # Test mixed edge directions
    reversed_edges = edges.copy()
    reversed_edges.index = pd.MultiIndex.from_tuples([(2, 1), (2, 3), (4, 3), (1, 4)],names=["u", "v"])
    result = nodelist_to_edgetuples(reversed_edges, [1, 2, 3, 4])
    assert result == [(2, 1), (2, 3), (4, 3)]


@pytest.fixture
def graph_unweighted():
    G = nx.Graph()
    G.add_edges_from([(1, 2), (2, 3), (3, 4), (1, 4)])

    return G

@pytest.fixture
def values_nodes():
    return {1: 10, 2: 20, 3: 30, 4: 40}

def test_node_to_edge_attributes(graph_unweighted, values_nodes):
    # Test average node attributes for each edge
    result = node_to_edge_attributes(values_nodes, graph_unweighted.edges)
    assert result == {(1, 2): 15, (1, 4): 25, (2, 3): 25, (3, 4): 35}

    # Test that all edges are included
    assert len(result) == graph_unweighted.number_of_edges()

    # Test with a list of edge tuples instead of an EdgeView
    edges = [(1, 2), (2, 3)]
    result = node_to_edge_attributes(values_nodes, edges)
    assert result == {(1, 2): 15, (2, 3): 25}

    # Test with floating-point node attributes
    float_values = {1: 1.5, 2: 2.5, 3: 3.5, 4: 4.5}
    result = node_to_edge_attributes(float_values, graph_unweighted.edges)
    assert result == {(1, 2): 2.0, (1, 4): 3.0, (2, 3): 3.0, (3, 4): 4.0}

    # Test with empty edges
    result = node_to_edge_attributes(values_nodes, [])
    assert result == {}