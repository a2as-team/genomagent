from collections import defaultdict

import plotly.graph_objects as go
import plotly.io as pio

model_data = {
    'GeneGPT Full': {
        'Gene Alias': {'acc': 0.80, 'total': 1.1195, 'cost': 0.02239},
        'Gene Name Conversion': {'acc': 1.0, 'total': 1.07514, 'cost': 0.0215028},
        'Gene SNP Association': {'acc': 1.0, 'total': 0.741135, 'cost': 0.0148227},
        'Gene Location': {'acc': 0.62, 'total': 0.885578, 'cost': 0.0177116},
        'SNP Location': {'acc': 1.0, 'total': 0.737986, 'cost': 0.0147597},
        'Gene Disease Association': {'acc': 0.76, 'total': 1.128959, 'cost': 0.0225792},
        'Protein-coding Genes': {'acc': 0.76, 'total': 0.998595, 'cost': 0.0199719},
        'DNA to Human Genome': {'acc': 0.44, 'total': 0.845606, 'cost': 0.0169121},
        'DNA to Multiple Species': {'acc': 0.86, 'total': 0.849127, 'cost': 0.0169825},
    },
    'GeneGPT Slim': {
        'Gene Alias': {'acc': 0.84, 'total': 0.829538, 'cost': 0.0165908},
        'Gene Name Conversion': {'acc': 1.0, 'total': 0.805798, 'cost': 0.0161160},
        'Gene SNP Association': {'acc': 1.0, 'total': 0.873870, 'cost': 0.0174774},
        'Gene Location': {'acc': 0.66, 'total': 0.816789, 'cost': 0.0163358},
        'SNP Location': {'acc': 0.98, 'total': 0.827661, 'cost': 0.0165532},
        'Gene Disease Association': {'acc': 0.66, 'total': 0.859893, 'cost': 0.0171979},
        'Protein-coding Genes': {'acc': 1.0, 'total': 0.815634, 'cost': 0.0163127},
        'DNA to Human Genome': {'acc': 0.44, 'total': 0.858894, 'cost': 0.0171779},
        'DNA to Multiple Species': {'acc': 0.88, 'total': 0.886601, 'cost': 0.0177320},
    },
    'GeneGPT Turbo': {
        'Gene Alias': {'acc': 0.64, 'total': 2.239139, 'cost': 0.0447828},
        'Gene Name Conversion': {'acc': 1.0, 'total': 2.150293, 'cost': 0.0430059},
        'Gene SNP Association': {'acc': 0.96, 'total': 1.482270, 'cost': 0.0296454},
        'Gene Location': {'acc': 0.54, 'total': 1.771156, 'cost': 0.0354231},
        'SNP Location': {'acc': 0.98, 'total': 1.475973, 'cost': 0.0295195},
        'Gene Disease Association': {'acc': 0.63, 'total': 2.257918, 'cost': 0.0451584},
        'Protein-coding Genes': {'acc': 0.96, 'total': 1.997190, 'cost': 0.0399438},
        'DNA to Human Genome': {'acc': 0.42, 'total': 1.691211, 'cost': 0.0338242},
        'DNA to Multiple Species': {'acc': 0.88, 'total': 1.698255, 'cost': 0.0339651},
    },
    'GenomeAgent (Ours)': {
        'Gene Alias': {'acc': 0.96, 'cost': 0.00416061, 'total': 0.208030},
        'Gene Name Conversion': {'acc': 1.0, 'cost': 0.004380037, 'total': 0.21900},
        'Gene SNP Association': {'acc': 1.0, 'cost': 0.00161922, 'total': 0.08096},
        'Gene Location': {'acc': 0.96, 'cost': 0.0120922, 'total': 0.604614},
        'SNP Location': {'acc': 0.98, 'cost': 0.00401642, 'total': 0.2008210},
        'Gene Disease Association': {'acc': 0.76, 'cost': 0.0016600097, 'total': 0.0830004},
        'Protein-coding Genes': {'acc': 1.0, 'cost': 0.00327856, 'total': 0.163928},
        'DNA to Human Genome': {'acc': 0.82, 'cost': 0.00591121, 'total': 0.29556095},
        'DNA to Multiple Species': {'acc': 0.88, 'cost': 0.00508627, 'total': 0.25431380},
    }
}


def get_all_total_values():
    all_total_values = defaultdict(list)
    for model_val in model_data.values():
        for category, values in model_val.items():
            all_total_values[category].append(values['total'])
    return dict(all_total_values)


total_values = get_all_total_values()


def scale_size(value, category, new_min=20.0, new_max=80.0):
    """Scale value to a pixel size range for Plotly markers."""
    tot_val = total_values[category]
    min_val = min(tot_val)
    max_val = max(tot_val)
    if max_val == min_val:
        return (new_max + new_min) / 2
    return new_min + (value - min_val) * (new_max - new_min) / (max_val - min_val)


def reverse_scale_size(value, category, min_val, max_val):
    tot_val = total_values[category]
    total_min = min(tot_val)
    total_max = max(tot_val)
    scaled = (value - total_min) / (total_max - total_min)  # 0..1
    inverted = 1 - scaled  # reverse direction
    return min_val + inverted * (max_val - min_val)


fig = go.Figure()

# Optional shaded "most attractive" region
fig.add_shape(
    type="rect",
    x0=0.0, x1=0.02,
    y0=0.8, y1=1.05,
    fillcolor="rgba(144, 238, 144, 0.3)",
    # line=dict(color="rgba(144, 238, 144, 1.0)", width=2)
    line_width=0,
)

fig.add_annotation(
    text="High Value Region",
    x=0.01, y=0.8,
    showarrow=False,
    font=dict(size=12, color="black"),
    bgcolor="rgba(144, 238, 144, 0.5)"
)

fig.update_xaxes(showline=True, linecolor="black", linewidth=2, mirror=False)
fig.update_yaxes(showline=True, linecolor="black", linewidth=2, mirror=False)

colors = {
    "Gene Alias": "#3498db",              # Bright blue
    "Gene Name Conversion": "#2ecc71",     # Emerald green
    "Gene SNP Association": "#e67e22",     # Carrot orange
    "Gene Location": "#e74c3c",            # Alizarin red
    'SNP Location': '#9b59b6',             # Amethyst purple
    'Gene Disease Association': '#f39c12', # Orange yellow
    'Protein-coding Genes': '#1abc9c',     # Turquoise
    'DNA to Human Genome': '#95a5a6',      # Gray
    'DNA to Multiple Species': '#34495e',  # Dark gray-blue
}

symbols = {
    'GeneGPT Full': 'circle',
    'GeneGPT Slim': 'square',
    'GeneGPT Turbo': 'octagon',
    'GenomeAgent (Ours)': 'pentagon',

}

# "circle"
#
# "square"
#
# "diamond"
#
# "triangle-up", "triangle-down", "triangle-left", "triangle-right"
#
# "pentagon", "hexagon", "hexagon2", "octagon"

# Add bubbles for each model (4 per model)
for model_name, model_info in model_data.items():
    for category, vals in model_info.items():
        cost = vals["cost"]
        total = vals["total"]
        acc = vals["acc"]

        fig.add_trace(go.Scatter(
            x=[cost],
            y=[acc],
            mode="markers+text",
            name=category,
            showlegend=(model_name == list(model_data.keys())[0]),
            textposition="top center",
            marker=dict(
                size=scale_size(vals["total"], category, 10, 80),  # scale bubble size
                color=colors[category],
                sizemode="area",
                line=dict(width=1),
                symbol=symbols[model_name],
                opacity=reverse_scale_size(vals["total"], category, 0.4, 0.9)
            )
        ))

# for model_name, symbol in symbols.items():
#     fig.add_trace(go.Scatter(
#         x=[None],
#         y=[None],
#         mode="markers",
#         marker=dict(symbol=symbol, size=14, color="white", line=dict(width=1.5, color="black")),
#         legendgroup="model_symbols",
#         name=f"{model_name}",
#         showlegend=True
#     ))

fig.update_layout(
    # title=dict(
    #     text="<span style='font-size:14px; color:#777;'>Bubble size represents normalized Total Cost per Task.</span><br>"
    #          "<span style='font-size:14px; color:#777;'>Color denotes task category; opacity is inversely proportional to total cost.</span>",
    #     x=1,
    #     y=0.20
    # ),
    xaxis=dict(
        title="Average Cost($USD) per question",
        tickprefix="$",
        gridcolor="rgba(200,200,200,0.3)"
    ),
    yaxis=dict(
        title="Performance",
        gridcolor="rgba(200,200,200,0.3)",
        range=[0.3, 1.1]
    ),
    plot_bgcolor="white",
    legend=dict(title="Model", itemsizing="constant", x=1.02, y=1),
    width=950,
    height=600
)

# fig.show()

pio.write_image(fig, "accuracy_vs_cost.png", scale=4, format="png")
