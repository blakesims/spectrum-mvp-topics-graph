import json

import networkx as nx
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Load the graph data
with open("vic_math_graph.json", "r") as f:
    graph_data = json.load(f)

# Create a directed graph
G = nx.DiGraph()

# Add nodes with attributes
for node in graph_data["nodes"]:
    # Store all node attributes except 'id' (which is already the node key)
    node_attrs = {k: v for k, v in node.items() if k != "id"}
    G.add_node(node["id"], **node_attrs)

# Add edges with types
for edge in graph_data["edges"]:
    G.add_edge(edge["source"], edge["target"], type=edge["type"])

# Define colors for different edge types
edge_colors = {
    "prerequisite": "#2E86AB",  # Blue
    "corequisite": "#A23B72",  # Purple
    "reinforcement": "#F18F01",  # Orange
}

# Continue from previous code...

# Define colors for different strands
strand_colors = {
    "Number": "#FF6B6B",
    "Algebra": "#4ECDC4",
    "Geometry": "#45B7D1",
    "Measurement": "#96CEB4",
    "Statistics": "#FFEAA7",
    "Probability": "#DDA0DD",
}

# Calculate layout using Kamada-Kawai or Spring layout
pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

# Create edge traces for different edge types
edge_traces = {}
for edge_type, color in edge_colors.items():
    edge_x = []
    edge_y = []
    for edge in G.edges(data=True):
        if edge[2]["type"] == edge_type:
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])

    edge_traces[edge_type] = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1, color=color),
        hoverinfo="none",
        mode="lines",
        name=edge_type.capitalize(),
        legendgroup=edge_type,
    )

# Create node trace
node_x = []
node_y = []
node_colors = []
node_text = []
node_hover = []

for node in G.nodes():
    x, y = pos[node]
    node_x.append(x)
    node_y.append(y)
    node_data = G.nodes[node]
    
    # Get node attributes with defaults
    node_strand = node_data.get("strand", "Unknown")
    node_name = node_data.get("name", node)  # Use node id as fallback
    node_year = node_data.get("year_introduced", "N/A")
    node_category = node_data.get("category", "N/A")
    
    node_colors.append(strand_colors.get(node_strand, "#999999"))
    node_text.append(
        node_name[:20] + "..."
        if len(node_name) > 20
        else node_name
    )

    # Create hover text
    in_edges = G.in_edges(node, data=True)
    out_edges = G.out_edges(node, data=True)

    hover_text = f"<b>{node_name}</b><br>"
    hover_text += f"Strand: {node_strand}<br>"
    hover_text += f"Year Introduced: {node_year}<br>"
    hover_text += f"Category: {node_category}<br><br>"

    if in_edges:
        hover_text += "<b>Prerequisites:</b><br>"
        for source, _, data in in_edges:
            if data["type"] == "prerequisite":
                source_name = G.nodes[source].get('name', source)
                hover_text += f"  • {source_name}<br>"

    if out_edges:
        hover_text += "<br><b>Leads to:</b><br>"
        for _, target, data in out_edges:
            if data["type"] == "prerequisite":
                target_name = G.nodes[target].get('name', target)
                hover_text += f"  • {target_name}<br>"

    node_hover.append(hover_text)

node_trace = go.Scatter(
    x=node_x,
    y=node_y,
    mode="markers+text",
    hoverinfo="text",
    hovertext=node_hover,
    text=node_text,
    textposition="top center",
    textfont=dict(size=8),
    marker=dict(color=node_colors, size=10, line=dict(width=2, color="white")),
)

# Create the figure
fig = go.Figure(
    data=list(edge_traces.values()) + [node_trace],
    layout=go.Layout(
        title="Victorian Junior Secondary Mathematics Dependency Graph",
        titlefont_size=16,
        showlegend=True,
        hovermode="closest",
        margin=dict(b=20, l=5, r=5, t=40),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=800,
        width=1200,
    ),
)

# Add legend for strands
for strand, color in strand_colors.items():
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            marker=dict(size=10, color=color),
            showlegend=True,
            name=f"{strand} Strand",
        )
    )

fig.show()

# Save as HTML
fig.write_html("math_dependency_graph.html")


# Analysis functions
def find_critical_path(start_node, end_node):
    """Find all paths from start to end node"""
    try:
        paths = list(nx.all_simple_paths(G, start_node, end_node))
        return paths
    except nx.NetworkXNoPath:
        return []


def get_prerequisites(node_id, recursive=True):
    """Get all prerequisites for a given topic"""
    if recursive:
        ancestors = nx.ancestors(G, node_id)
        return [G.nodes[n].get("name", n) for n in ancestors]
    else:
        predecessors = list(G.predecessors(node_id))
        return [G.nodes[n].get("name", n) for n in predecessors]


def get_dependent_topics(node_id):
    """Get all topics that depend on this one"""
    descendants = nx.descendants(G, node_id)
    return [G.nodes[n].get("name", n) for n in descendants]


def find_isolated_topics():
    """Find topics with no prerequisites or dependents"""
    isolated = []
    for node in G.nodes():
        if G.in_degree(node) == 0 and G.out_degree(node) == 0:
            isolated.append(G.nodes[node].get("name", node))
    return isolated


def get_year_progression(year):
    """Get all topics introduced in a specific year"""
    topics = []
    for node in G.nodes():
        if G.nodes[node].get("year_introduced") == year:
            topics.append(
                {
                    "name": G.nodes[node].get("name", node),
                    "strand": G.nodes[node].get("strand", "Unknown"),
                    "prerequisites": len(list(G.predecessors(node))),
                }
            )
    return sorted(topics, key=lambda x: x["prerequisites"])


# Example usage
print("Topics with most dependencies:")
dependency_counts = [(node, len(list(nx.descendants(G, node)))) for node in G.nodes()]
dependency_counts.sort(key=lambda x: x[1], reverse=True)
for node, count in dependency_counts[:10]:
    node_name = G.nodes[node].get('name', node)
    print(f"  {node_name}: {count} dependent topics")

print("\nYear 7 Foundation Topics (no prerequisites):")
for node in G.nodes():
    if G.nodes[node].get("year_introduced") == 7 and G.in_degree(node) == 0:
        node_name = G.nodes[node].get('name', node)
        print(f"  • {node_name}")
