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

def create_ranked_layout(G, graph_data):
    """Create a hierarchical layout with ranking based on longest path from sources within each year/strand"""
    pos = {}
    node_ranks = {}
    
    # Define strand positions (horizontal columns)
    strand_x_positions = {
        "Number": 0,
        "Algebra": 1,
        "Geometry": 2,
        "Measurement": 3,
        "Statistics": 4,
        "Probability": 5,
    }
    
    # Group nodes by strand and year
    nodes_by_strand_year = defaultdict(lambda: defaultdict(list))
    for node in G.nodes():
        node_data = G.nodes[node]
        strand = node_data.get("strand", "Unknown")
        year = node_data.get("year_introduced", 7)
        nodes_by_strand_year[strand][year].append(node)
    
    def calculate_rank_within_group(nodes_in_group):
        """Calculate rank based on longest path from sources within the group"""
        ranks = {}
        visited = set()
        
        # Create subgraph for this group with only prerequisite edges
        subgraph_edges = []
        for node in nodes_in_group:
            for pred in G.predecessors(node):
                if pred in nodes_in_group:
                    edge_data = G.edges[pred, node]
                    if edge_data.get("type") == "prerequisite":
                        subgraph_edges.append((pred, node))
        
        def get_rank(node):
            if node in visited:
                return ranks.get(node, 0)
            
            visited.add(node)
            
            # Find predecessors within this group
            preds_in_group = []
            for pred, succ in subgraph_edges:
                if succ == node and pred in nodes_in_group:
                    preds_in_group.append(pred)
            
            if not preds_in_group:
                # Source node - rank 0
                ranks[node] = 0
            else:
                # Rank is one more than the highest predecessor rank
                pred_ranks = [get_rank(pred) for pred in preds_in_group]
                ranks[node] = max(pred_ranks) + 1
            
            return ranks[node]
        
        # Calculate ranks for all nodes
        for node in nodes_in_group:
            get_rank(node)
        
        return ranks
    
    # Calculate positions
    x_spacing = 400  # Horizontal spacing between strands
    y_spacing = 500  # Vertical spacing between years
    rank_height = 60  # Vertical spacing between ranks within a year
    node_width = 12  # Horizontal spacing between nodes in same rank
    
    for strand, x_base in strand_x_positions.items():
        if strand not in nodes_by_strand_year:
            continue
            
        for year in sorted(nodes_by_strand_year[strand].keys()):
            nodes = nodes_by_strand_year[strand][year]
            
            # Calculate ranks within this year/strand group
            ranks = calculate_rank_within_group(nodes)
            
            # Group nodes by rank
            nodes_by_rank = defaultdict(list)
            for node in nodes:
                rank = ranks[node]
                nodes_by_rank[rank].append(node)
                node_ranks[node] = rank
            
            # Position nodes
            for rank_level in sorted(nodes_by_rank.keys()):
                rank_nodes = nodes_by_rank[rank_level]
                num_nodes = len(rank_nodes)
                
                # Calculate base positions
                y_base = (year - 7) * y_spacing  # Year 7 at bottom, Year 10 at top
                y_rank_offset = rank_level * rank_height  # Higher ranks go up
                
                # Position nodes in a grid within the rank
                for i, node in enumerate(sorted(rank_nodes)):  # Sort for consistency
                    # Horizontal position: center nodes within the strand column
                    x_offset = (i - (num_nodes - 1) / 2) * node_width
                    x = x_base * x_spacing + x_offset
                    
                    # Vertical position: year base + rank offset
                    y = y_base + y_rank_offset
                    
                    pos[node] = (x, y)
    
    return pos, node_ranks

# Create the ranked layout
pos, node_ranks = create_ranked_layout(G, graph_data)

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
    
    # Add rank level to display name
    rank_level = node_ranks.get(node, 0)
    display_name = f"[R{rank_level}] {node_name[:18]}..." if len(node_name) > 18 else f"[R{rank_level}] {node_name}"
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
    hover_text += f"<b>Rank Level: {rank_level}</b> (longest path from sources)<br><br>"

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
                    source_rank = node_ranks.get(source, 0)
                    hover_text += f"  • {source_name} (R{source_rank})<br>"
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
                target_rank = node_ranks.get(target, 0)
                hover_text += f"  • {target_name} (R{target_rank})<br>"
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

# Add year level background shapes with rank indicators
shapes = []
year_labels = []
for year in [7, 8, 9, 10]:
    y_pos = (year - 7) * 500  # Match the y_spacing value
    
    # Add main year background
    shapes.append(
        dict(
            type="rect",
            xref="x",
            yref="y",
            x0=-300,
            x1=2300,
            y0=y_pos - 50,
            y1=y_pos + 300,  # Larger to accommodate more ranks
            fillcolor="lightgray" if year % 2 == 0 else "white",
            opacity=0.1,
            layer="below",
            line=dict(width=0),
        )
    )
    
    # Add rank level grid lines
    max_ranks = 6  # Expected maximum ranks
    for rank_level in range(max_ranks):
        shapes.append(
            dict(
                type="line",
                xref="x",
                yref="y",
                x0=-300,
                x1=2300,
                y0=y_pos + rank_level * 60,
                y1=y_pos + rank_level * 60,
                line=dict(color="lightblue", width=0.5, dash="dot"),
                opacity=0.4,
            )
        )
    
    # Add year labels
    year_labels.append(
        go.Scatter(
            x=[-250],
            y=[y_pos + 150],  # Center in year band
            mode="text",
            text=[f"Year {year}"],
            textfont=dict(size=14, color="black", family="bold"),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    
    # Add rank labels for this year
    for rank_level in range(5):
        year_labels.append(
            go.Scatter(
                x=[-280],
                y=[y_pos + rank_level * 60],
                mode="text",
                text=[f"R{rank_level}"],
                textfont=dict(size=9, color="blue"),
                textposition="middle right",
                showlegend=False,
                hoverinfo="skip",
            )
        )

# Add strand labels at the bottom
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
            y=[-250],  # Move labels to bottom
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
            text="Victorian Junior Secondary Mathematics - Ranked by Learning Progression",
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
            range=[-350, 2200],  # Increased to accommodate more ranks
        ),
        height=1400,  # Increased height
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
fig.write_html("math_dependency_graph_ranked.html")

print("\nRanked visualization created successfully!")
print("Open 'math_dependency_graph_ranked.html' to view the graph.")

# Analysis of ranking structure
print("\n=== Ranking Analysis ===")
for year in [7, 8, 9, 10]:
    print(f"\nYear {year}:")
    year_nodes = [n for n in G.nodes() if G.nodes[n].get("year_introduced") == year]
    rank_counts = defaultdict(int)
    for node in year_nodes:
        rank_level = node_ranks.get(node, 0)
        rank_counts[rank_level] += 1
    
    for rank_level in sorted(rank_counts.keys()):
        print(f"  Rank {rank_level}: {rank_counts[rank_level]} nodes")

# Find longest dependency chains within each year
print("\n=== Longest Chains by Year ===")
for year in [7, 8, 9, 10]:
    year_nodes = [n for n in G.nodes() if G.nodes[n].get("year_introduced") == year]
    if year_nodes:
        max_rank = max(node_ranks.get(node, 0) for node in year_nodes)
        print(f"Year {year}: Chain length {max_rank + 1}")
        
        # Show nodes at highest rank
        highest_rank_nodes = [n for n in year_nodes if node_ranks.get(n, 0) == max_rank]
        for node in highest_rank_nodes:
            node_name = G.nodes[node].get("name", node)
            strand = G.nodes[node].get("strand", "?")
            print(f"  • {node_name} ({strand})")

# Verify ranking correctness - check for backward edges
print("\n=== Ranking Verification ===")
backward_edges = 0
for edge in G.edges(data=True):
    if edge[2]["type"] == "prerequisite":
        source_rank = node_ranks.get(edge[0], 0)
        target_rank = node_ranks.get(edge[1], 0)
        source_year = G.nodes[edge[0]].get("year_introduced", 7)
        target_year = G.nodes[edge[1]].get("year_introduced", 7)
        
        # Check within same year
        if source_year == target_year and source_rank >= target_rank:
            backward_edges += 1
            if backward_edges <= 5:  # Show first 5 examples
                print(f"  Backward edge: {G.nodes[edge[0]].get('name', edge[0])} -> {G.nodes[edge[1]].get('name', edge[1])}")

print(f"Total backward edges within same year: {backward_edges}")
if backward_edges == 0:
    print("✅ All prerequisite relationships respect ranking!")