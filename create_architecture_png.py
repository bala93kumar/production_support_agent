#!/usr/bin/env python3
"""
Generate architecture diagram as PNG using matplotlib and graphviz
"""

import os
import subprocess
from pathlib import Path

def create_architecture_diagram_graphviz():
    """Create architecture diagram using Graphviz DOT language"""
    
    dot_content = """
    digraph ArchitectureDiagram {
        rankdir=TB;
        node [shape=box, style=filled, fillcolor=lightblue, fontname=Arial];
        edge [fontname=Arial, fontsize=10];
        
        // External Systems
        databricks_api [label="Databricks API", fillcolor=lightcoral, shape=box3d];
        azure_openai_api [label="Azure OpenAI API\n(GPT-4 Turbo)", fillcolor=lightcoral, shape=box3d];
        smtp_server [label="SMTP Server\n(Email)", fillcolor=lightcoral, shape=box3d];
        
        // Main Agent
        agent [label="AIProductionSupportAgent\n(Main Orchestrator)", fillcolor=lightgreen, fontsize=12, style="filled,bold"];
        
        // Error Analysis Layer
        hybrid_analyzer [label="HybridErrorAnalyzer\n(Smart Router)", fillcolor=lightyellow];
        
        // Analysis Paths
        error_analyzer [label="ErrorAnalyzer\n(Rule-Based)\n1ms, $0", fillcolor=lightblue];
        ai_analyzer [label="AIErrorAnalyzer\n(Azure OpenAI)\n2-5s, $0.01-0.05", fillcolor=lightblue];
        
        // Action Handlers
        retry_handler [label="Retry Handler", fillcolor=lightcyan];
        email_handler [label="EmailHandler", fillcolor=lightcyan];
        param_handler [label="Parameter\nAdjustment", fillcolor=lightcyan];
        escalate_handler [label="Escalation\nHandler", fillcolor=lightcyan];
        
        // Supporting Components
        databricks_client [label="DatabricksClient\n(API Wrapper)", fillcolor=lightsteelblue];
        logger [label="Logger\n(Tracking)", fillcolor=lightsteelblue];
        config [label="Configuration\n(config.yaml)", fillcolor=lightsteelblue];
        
        // Connections - API Layer
        databricks_api -> databricks_client [label="Query/Retry Jobs"];
        azure_openai_api -> ai_analyzer [label="Error Analysis"];
        smtp_server -> email_handler [label="Send Emails"];
        
        // Connections - Main Flow
        agent -> databricks_client [label="1. Get Failed Jobs"];
        agent -> hybrid_analyzer [label="2. Analyze Errors"];
        agent -> config [label="Load Config"];
        
        // Connections - Analysis Router
        hybrid_analyzer -> error_analyzer [label="Fast Path (60%)"];
        hybrid_analyzer -> ai_analyzer [label="Complex Path (40%)"];
        
        // Connections - Actions
        agent -> retry_handler [label="Retry Action"];
        agent -> email_handler [label="Send Alert"];
        agent -> param_handler [label="Adjust & Rerun"];
        agent -> escalate_handler [label="Escalate"];
        
        // Connections - Handlers Back
        retry_handler -> databricks_client [label="Queue Job"];
        email_handler -> smtp_server [label="Send Mail"];
        param_handler -> databricks_client [label="Run with Params"];
        escalate_handler -> logger [label="Log Alert"];
        
        // Legend
        {rank=same; note1}
        note1 [label="🟢 Green: Core Agent | 🟡 Yellow: Router | 🔵 Blue: Analysis | 🔷 Cyan: Actions | 🔴 Red: External", 
               shape=note, fillcolor=white, fontsize=9];
    }
    """
    
    # Write DOT file
    dot_file = Path("architecture_diagram.dot")
    dot_file.write_text(dot_content, encoding='utf-8')
    
    # Convert to PNG using graphviz
    try:
        subprocess.run(
            ["dot", "-Tpng", str(dot_file), "-o", "architecture_diagram.png"],
            check=True,
            capture_output=True
        )
        print("✅ Successfully created architecture_diagram.png using Graphviz")
        return True
    except Exception as e:
        print(f"❌ Graphviz method failed: {e}")
        return False


def create_architecture_diagram_matplotlib():
    """Fallback: Create architecture diagram using matplotlib"""
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    
    fig, ax = plt.subplots(1, 1, figsize=(16, 12), dpi=150)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 12)
    ax.axis('off')
    
    # Title
    ax.text(8, 11.5, 'Databricks Production Support AI Agent - Architecture', 
            fontsize=18, fontweight='bold', ha='center')
    
    # Color scheme
    color_external = '#FFB6C6'
    color_core = '#90EE90'
    color_router = '#FFFFE0'
    color_analysis = '#ADD8E6'
    color_action = '#B0E0E6'
    color_support = '#B0C4DE'
    
    def draw_box(ax, x, y, width, height, label, color, fontsize=10):
        """Draw a colored box with text"""
        box = FancyBboxPatch((x - width/2, y - height/2), width, height,
                            boxstyle="round,pad=0.05", 
                            edgecolor='black', facecolor=color, linewidth=2)
        ax.add_patch(box)
        ax.text(x, y, label, ha='center', va='center', fontsize=fontsize, 
               fontweight='bold', wrap=True)
    
    def draw_arrow(ax, x1, y1, x2, y2, label='', color='black'):
        """Draw an arrow between boxes"""
        arrow = FancyArrowPatch((x1, y1), (x2, y2),
                              arrowstyle='->', mutation_scale=20, 
                              color=color, linewidth=2)
        ax.add_patch(arrow)
        if label:
            mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mid_x + 0.3, mid_y, label, fontsize=8, style='italic')
    
    # External Systems (Top)
    draw_box(ax, 2, 10.5, 2, 0.8, 'Databricks API', color_external, 10)
    draw_box(ax, 8, 10.5, 2, 0.8, 'Azure OpenAI API', color_external, 10)
    draw_box(ax, 14, 10.5, 2, 0.8, 'SMTP Server', color_external, 10)
    
    # Main Agent (Center top)
    draw_box(ax, 8, 9, 3.5, 1, 'AIProductionSupportAgent\n(Orchestrator)', color_core, 11)
    
    # Arrows from external to agent
    draw_arrow(ax, 2, 10, 6.5, 9.2)
    draw_arrow(ax, 8, 10, 8, 9.5)
    draw_arrow(ax, 14, 10, 9.5, 9.2)
    
    # Configuration and Logger
    draw_box(ax, 1.5, 7.5, 2, 0.7, 'Configuration', color_support, 9)
    draw_box(ax, 14.5, 7.5, 2, 0.7, 'Logger', color_support, 9)
    
    draw_arrow(ax, 3.5, 8, 6.5, 8.5, 'Load Config')
    draw_arrow(ax, 12.5, 8, 9.5, 8.5, 'Log Results')
    
    # Databricks Client
    draw_box(ax, 8, 7.5, 2.5, 0.7, 'DatabricksClient', color_support, 9)
    draw_arrow(ax, 8, 8.5, 8, 7.95)
    
    # Hybrid Analyzer (Router)
    draw_box(ax, 8, 6, 3, 0.8, 'HybridErrorAnalyzer\n(Smart Router)', color_router, 10)
    draw_arrow(ax, 8, 8.5, 8, 6.4)
    
    # Analysis Paths
    draw_box(ax, 3.5, 4.5, 3, 1, 'ErrorAnalyzer\n(Rule-Based)\n1ms, $0\n(60% cases)', color_analysis, 9)
    draw_box(ax, 12.5, 4.5, 3, 1, 'AIErrorAnalyzer\n(Azure OpenAI)\n2-5s, $0.01-0.05\n(40% cases)', color_analysis, 9)
    
    draw_arrow(ax, 6.5, 5.8, 4.5, 5)
    draw_arrow(ax, 9.5, 5.8, 11.5, 5)
    
    # Action Handlers
    draw_box(ax, 2, 2.5, 2, 0.7, 'Retry Handler', color_action, 9)
    draw_box(ax, 6, 2.5, 2, 0.7, 'Email Handler', color_action, 9)
    draw_box(ax, 10, 2.5, 2, 0.7, 'Param Handler', color_action, 9)
    draw_box(ax, 14, 2.5, 2, 0.7, 'Escalate', color_action, 9)
    
    # Results converging
    draw_arrow(ax, 3.5, 4, 2.5, 2.9)
    draw_arrow(ax, 5, 4, 6, 2.9)
    draw_arrow(ax, 11, 4, 10, 2.9)
    draw_arrow(ax, 12.5, 4, 14, 2.9)
    
    # Action connections to external
    draw_arrow(ax, 2, 2, 2, 0.8, 'Resubmit')
    draw_arrow(ax, 6, 2, 8, 0.8, 'Send Alert')
    draw_arrow(ax, 10, 2, 8, 0.8, 'Run Job')
    draw_arrow(ax, 14, 2, 14.5, 1, 'Log Alert')
    
    # Legend
    legend_y = 0.3
    legend_items = [
        (color_core, '🟢 Core Agent'),
        (color_router, '🟡 Router'),
        (color_analysis, '🔵 Analysis'),
        (color_action, '🔷 Actions'),
        (color_external, '🔴 External'),
        (color_support, '⚙️ Support'),
    ]
    
    x_pos = 1
    for color, label in legend_items:
        box = FancyBboxPatch((x_pos, legend_y - 0.15), 0.3, 0.3,
                            edgecolor='black', facecolor=color, linewidth=1)
        ax.add_patch(box)
        ax.text(x_pos + 0.5, legend_y, label, fontsize=8, va='center')
        x_pos += 2.2
    
    # Save figure
    plt.tight_layout()
    plt.savefig('architecture_diagram.png', dpi=150, bbox_inches='tight', facecolor='white')
    print("✅ Successfully created architecture_diagram.png using Matplotlib")
    plt.close()
    return True


if __name__ == '__main__':
    print("🎨 Creating Architecture Diagram as PNG...\n")
    
    # Try Graphviz first (produces better results)
    if not create_architecture_diagram_graphviz():
        print("\n📊 Falling back to Matplotlib...\n")
        create_architecture_diagram_matplotlib()
    
    if os.path.exists('architecture_diagram.png'):
        file_size = os.path.getsize('architecture_diagram.png') / 1024
        print(f"\n✅ PNG file created successfully!")
        print(f"📄 File: architecture_diagram.png")
        print(f"📊 Size: {file_size:.1f} KB")
        print(f"📍 Location: {os.path.abspath('architecture_diagram.png')}")
    else:
        print("❌ Failed to create PNG file")
