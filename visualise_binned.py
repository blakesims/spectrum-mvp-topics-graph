import json
import networkx as nx
import numpy as np
import plotly.graph_objects as go
from collections import defaultdict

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
    # Add missing nodes if they're referenced in edges but not in nodes
    if edge["source"] not in G.nodes:
        G.add_node(edge["source"], name=edge["source"], strand="Unknown", year_introduced=7, category="unknown")
    if edge["target"] not in G.nodes:
        G.add_node(edge["target"], name=edge["target"], strand="Unknown", year_introduced=7, category="unknown")
    G.add_edge(edge["source"], edge["target"], type=edge["type"])

# Define colors for different edge types
edge_colors = {
    "prerequisite": "#2E86AB",  # Blue
    "corequisite": "#A23B72",  # Purple
    "reinforcement": "#F18F01",  # Orange
}

# Define colors for different strands
strand_colors = {
    "Number": "#FF6B6B",
    "Algebra": "#4ECDC4",
    "Geometry": "#45B7D1",
    "Measurement": "#96CEB4",
    "Statistics": "#FFEAA7",
    "Probability": "#DDA0DD",
}

def create_binned_layout(G, graph_data):
    """Create a hierarchical layout with binning based on same-year prerequisites"""
    pos = {}
    
    # Define strand positions (horizontal columns)
    strand_x_positions = {
        "Number": 0,
        "Algebra": 1,
        "Geometry": 2,
        "Measurement": 3,
        "Statistics": 4,
        "Probability": 5,
    }
    
    # First, calculate same-year in-degree for all nodes
    same_year_in_degree = {}
    for node in G.nodes():
        node_year = G.nodes[node].get("year_introduced", 7)
        count = 0
        for predecessor in G.predecessors(node):
            pred_year = G.nodes[predecessor].get("year_introduced", 7)
            # Check if it's a prerequisite edge from the same year
            if pred_year == node_year:
                edge_data = G.edges[predecessor, node]
                if edge_data.get("type") == "prerequisite":
                    count += 1
        same_year_in_degree[node] = count
    
    # Group nodes by strand, year, and bin
    nodes_by_strand_year_bin = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for node in G.nodes():
        node_data = G.nodes[node]
        strand = node_data.get("strand", "Unknown")
        year = node_data.get("year_introduced", 7)
        bin_level = same_year_in_degree[node]
        nodes_by_strand_year_bin[strand][year][bin_level].append(node)
    
    # Calculate positions
    x_spacing = 400  # Horizontal spacing between strands (increased for more room)
    y_spacing = 400  # Vertical spacing between years
    bin_height = 50  # Vertical spacing between bins within a year
    node_width = 15  # Horizontal spacing between nodes in same bin
    
    for strand, x_base in strand_x_positions.items():
        if strand not in nodes_by_strand_year_bin:
            continue
            
        for year in sorted(nodes_by_strand_year_bin[strand].keys()):
            year_bins = nodes_by_strand_year_bin[strand][year]
            
            # Process each bin level
            for bin_level in sorted(year_bins.keys()):
                nodes = year_bins[bin_level]
                num_nodes = len(nodes)
                
                # Calculate base positions
                y_base = (year - 7) * y_spacing  # Year 7 at bottom, Year 10 at top
                y_bin_offset = bin_level * bin_height  # Higher bins go up
                
                # Position nodes in a grid within the bin
                for i, node in enumerate(sorted(nodes)):  # Sort for consistency
                    # Horizontal position: center nodes within the strand column
                    x_offset = (i - (num_nodes - 1) / 2) * node_width
                    x = x_base * x_spacing + x_offset
                    
                    # Vertical position: year base + bin offset
                    y = y_base + y_bin_offset
                    
                    pos[node] = (x, y)
    
    return pos, same_year_in_degree

# Create the binned layout
pos, same_year_in_degree = create_binned_layout(G, graph_data)

# Create edge traces for different edge types with curved paths
def create_curved_edge(x0, y0, x1, y1, curve_scale=0.2):
    """Create a curved edge path between two points"""
    # Calculate midpoint
    mid_x = (x0 + x1) / 2
    mid_y = (y0 + y1) / 2
    
    # Calculate control point offset for bezier curve
    dx = x1 - x0
    dy = y1 - y0
    
    # Offset perpendicular to the line
    offset = curve_scale * np.sqrt(dx**2 + dy**2)
    if dx != 0:
        ctrl_x = mid_x - dy/np.sqrt(dx**2 + dy**2) * offset * 0.3
        ctrl_y = mid_y + dx/np.sqrt(dx**2 + dy**2) * offset * 0.3
    else:
        ctrl_x = mid_x + offset * 0.3
        ctrl_y = mid_y
    
    # Generate curved path points
    t = np.linspace(0, 1, 20)
    curve_x = (1-t)**2 * x0 + 2*(1-t)*t * ctrl_x + t**2 * x1
    curve_y = (1-t)**2 * y0 + 2*(1-t)*t * ctrl_y + t**2 * y1
    
    return curve_x, curve_y

edge_traces = {}
for edge_type, color in edge_colors.items():
    edge_x = []
    edge_y = []
    for edge in G.edges(data=True):
        if edge[2]["type"] == edge_type:
            # Skip edges with missing nodes in position dictionary
            if edge[0] not in pos or edge[1] not in pos:
                continue
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            
            # Use straight lines for same-strand connections, curves for cross-strand
            source_strand = G.nodes[edge[0]].get("strand")
            target_strand = G.nodes[edge[1]].get("strand")
            
            if source_strand == target_strand:
                # Straight line for same strand
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])
            else:
                # Curved line for cross-strand
                curve_x, curve_y = create_curved_edge(x0, y0, x1, y1)
                edge_x.extend(list(curve_x) + [None])
                edge_y.extend(list(curve_y) + [None])

    edge_traces[edge_type] = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1, color=color),
        hoverinfo="none",
        mode="lines",
        name=edge_type.capitalize(),
        legendgroup=edge_type,
        opacity=0.5,
    )

# Create node trace
node_x = []
node_y = []
node_colors = []
node_text = []
node_hover = []
node_sizes = []

for node in G.nodes():
    # Skip nodes that don't have positions (missing from original data)
    if node not in pos:
        continue
    x, y = pos[node]
    node_x.append(x)
    node_y.append(y)
    node_data = G.nodes[node]
    
    # Get node attributes with defaults
    node_strand = node_data.get("strand", "Unknown")
    node_name = node_data.get("name", node)
    node_year = node_data.get("year_introduced", "N/A")
    node_category = node_data.get("category", "N/A")
    
    node_colors.append(strand_colors.get(node_strand, "#999999"))
    
    # Add bin level to display name
    bin_level = same_year_in_degree[node]
    display_name = f"[B{bin_level}] {node_name[:20]}..." if len(node_name) > 20 else f"[B{bin_level}] {node_name}"
    node_text.append(display_name)
    
    # Calculate node importance (more dependencies = larger node)
    in_degree = G.in_degree(node)
    out_degree = G.out_degree(node)
    node_size = 10 + min(in_degree + out_degree, 10) * 2
    node_sizes.append(node_size)

    # Create hover text
    in_edges = G.in_edges(node, data=True)
    out_edges = G.out_edges(node, data=True)

    hover_text = f"<b>{node_name}</b><br>"
    hover_text += f"Strand: {node_strand}<br>"
    hover_text += f"Year Introduced: {node_year}<br>"
    hover_text += f"Category: {node_category}<br>"
    hover_text += f"<b>Bin Level: {bin_level}</b> (same-year prerequisites)<br><br>"

    if in_edges:
        prereqs = [e for e in in_edges if e[2]["type"] == "prerequisite"]
        if prereqs:
            # Separate same-year and cross-year prerequisites
            same_year_prereqs = []
            cross_year_prereqs = []
            for source, _, _ in prereqs:
                source_year = G.nodes[source].get("year_introduced", 7)
                if source_year == node_year:
                    same_year_prereqs.append(source)
                else:
                    cross_year_prereqs.append(source)
            
            if same_year_prereqs:
                hover_text += "<b>Same-year Prerequisites:</b><br>"
                for source in same_year_prereqs[:3]:
                    source_name = G.nodes[source].get('name', source)
                    hover_text += f"  • {source_name}<br>"
                if len(same_year_prereqs) > 3:
                    hover_text += f"  ... and {len(same_year_prereqs)-3} more<br>"
            
            if cross_year_prereqs:
                hover_text += "<br><b>Cross-year Prerequisites:</b><br>"
                for source in cross_year_prereqs[:3]:
                    source_name = G.nodes[source].get('name', source)
                    source_year = G.nodes[source].get("year_introduced", "?")
                    hover_text += f"  • {source_name} (Y{source_year})<br>"
                if len(cross_year_prereqs) > 3:
                    hover_text += f"  ... and {len(cross_year_prereqs)-3} more<br>"

    if out_edges:
        leads_to = [e for e in out_edges if e[2]["type"] == "prerequisite"]
        if leads_to:
            hover_text += "<br><b>Leads to:</b><br>"
            for _, target, _ in leads_to[:5]:
                target_name = G.nodes[target].get('name', target)
                hover_text += f"  • {target_name}<br>"
            if len(leads_to) > 5:
                hover_text += f"  ... and {len(leads_to)-5} more<br>"

    node_hover.append(hover_text)

node_trace = go.Scatter(
    x=node_x,
    y=node_y,
    mode="markers+text",
    hoverinfo="text",
    hovertext=node_hover,
    text=node_text,
    textposition="top center",
    textfont=dict(size=7),
    marker=dict(
        color=node_colors,
        size=node_sizes,
        line=dict(width=2, color="white"),
        sizemode='diameter',
    ),
)

# Add year level background shapes with bin indicators
shapes = []
year_labels = []
for year in [7, 8, 9, 10]:
    y_pos = (year - 7) * 400  # Match the y_spacing value
    
    # Add main year background
    shapes.append(
        dict(
            type="rect",
            xref="x",
            yref="y",
            x0=-300,
            x1=2300,
            y0=y_pos - 50,
            y1=y_pos + 150,
            fillcolor="lightgray" if year % 2 == 0 else "white",
            opacity=0.1,
            layer="below",
            line=dict(width=0),
        )
    )
    
    # Add bin level indicators
    max_bins = 3  # Maximum expected bins
    for bin_level in range(max_bins):
        shapes.append(
            dict(
                type="line",
                xref="x",
                yref="y",
                x0=-300,
                x1=2300,
                y0=y_pos + bin_level * 50,
                y1=y_pos + bin_level * 50,
                line=dict(color="gray", width=0.5, dash="dot"),
                opacity=0.3,
            )
        )
    
    # Add year labels
    year_labels.append(
        go.Scatter(
            x=[-250],
            y=[y_pos],
            mode="text",
            text=[f"Year {year}"],
            textfont=dict(size=14, color="black"),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    
    # Add bin labels for this year
    for bin_level in range(3):
        year_labels.append(
            go.Scatter(
                x=[-250],
                y=[y_pos + bin_level * 50],
                mode="text",
                text=[f"Bin {bin_level}"],
                textfont=dict(size=10, color="gray"),
                textposition="middle right",
                showlegend=False,
                hoverinfo="skip",
            )
        )

# Add strand labels at the top
strand_labels = []
for strand, x_pos in {
    "Number": 0,
    "Algebra": 1,
    "Geometry": 2,
    "Measurement": 3,
    "Statistics": 4,
    "Probability": 5,
}.items():
    strand_labels.append(
        go.Scatter(
            x=[x_pos * 400],  # Match the x_spacing value
            y=[-250],  # Move labels to bottom since we inverted
            mode="text",
            text=[strand],
            textfont=dict(size=16, color=strand_colors[strand], family="bold"),
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Create the figure
fig = go.Figure(
    data=list(edge_traces.values()) + [node_trace] + year_labels + strand_labels,
    layout=go.Layout(
        title=dict(
            text="Victorian Junior Secondary Mathematics - Binned by Same-Year Prerequisites",
            font=dict(size=18)
        ),
        showlegend=True,
        hovermode="closest",
        margin=dict(b=80, l=200, r=40, t=80),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=[-400, 2400],
        ),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            range=[-350, 1500],
        ),
        height=1200,
        width=2000,
        shapes=shapes,
        plot_bgcolor="white",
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

# Update layout for better interaction
fig.update_layout(
    dragmode='pan',
    legend=dict(
        yanchor="top",
        y=0.99,
        xanchor="left",
        x=0.01,
        bgcolor="rgba(255,255,255,0.8)",
    )
)

fig.show()

# Save as HTML
fig.write_html("math_dependency_graph_binned.html")

print("\nBinned visualization created successfully!")
print("Open 'math_dependency_graph_binned.html' to view the graph.")

# Analysis of binning structure
print("\n=== Binning Analysis ===")
for year in [7, 8, 9, 10]:
    print(f"\nYear {year}:")
    year_nodes = [n for n in G.nodes() if G.nodes[n].get("year_introduced") == year]
    bin_counts = defaultdict(int)
    for node in year_nodes:
        bin_level = same_year_in_degree[node]
        bin_counts[bin_level] += 1
    
    for bin_level in sorted(bin_counts.keys()):
        print(f"  Bin {bin_level}: {bin_counts[bin_level]} nodes")

# Find nodes with highest same-year dependencies
print("\n=== Nodes with Most Same-Year Prerequisites ===")
sorted_nodes = sorted(same_year_in_degree.items(), key=lambda x: x[1], reverse=True)
for node, count in sorted_nodes[:10]:
    if count > 0:
        node_name = G.nodes[node].get("name", node)
        year = G.nodes[node].get("year_introduced", "?")
        print(f"  {node_name} (Year {year}): {count} same-year prerequisites")