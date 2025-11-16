"""
Azure Architecture Diagram Generator for Contoso Medical Portal
Generates PNG, DOT, and Draw.io format diagrams reflecting instructions.md
"""

import subprocess
from diagrams import Diagram, Cluster, Edge
from diagrams.azure.compute import AppServices, FunctionApps
from diagrams.azure.network import (
    ApplicationGateway, FrontDoors, NetworkSecurityGroupsClassic, 
    Firewall, RouteTables, PrivateEndpoint
)
from diagrams.azure.database import SQLServers, SQLDatabases
from diagrams.azure.storage import StorageAccounts
from diagrams.azure.security import KeyVaults
from diagrams.azure.integration import ServiceBus
from diagrams.azure.analytics import LogAnalyticsWorkspaces
from diagrams.azure.devops import ApplicationInsights
from diagrams.onprem.client import Users

# Graph attributes for clean layout
graph_attr = {
    "splines": "ortho",
    "nodesep": "0.8",
    "ranksep": "1.2",
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
    "compound": "true"
}

# Cluster attributes for different tiers
vnet_cluster_attr = {
    "fontsize": "14",
    "bgcolor": "#E8F4F8",
    "style": "dashed",
    "margin": "25"
}

asp_cluster_attr = {
    "fontsize": "12",
    "bgcolor": "none",
    "style": "dotted",
    "margin": "10"
}

frontend_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#E3F2FD", # Light Blue
    "style": "rounded",
    "margin": "15"
}

backend_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#F3E5F5", # Light Purple
    "style": "rounded",
    "margin": "15"
}

data_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#FFF3E0", # Light Orange
    "style": "rounded",
    "margin": "15"
}

firewall_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#FFEBEE", # Light Red
    "style": "rounded",
    "margin": "15"
}

monitoring_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#E8F5E9", # Light Green
    "style": "rounded",
    "margin": "15"
}

# Create the diagram
with Diagram(
    "Contoso Architecture",
    filename="diagrams/contoso_architecture",
    outformat=["png", "dot"],
    show=False,
    direction="TB",
    graph_attr=graph_attr
):
    
    # External users
    users = Users("Users")
    
    # External Services
    afd = FrontDoors("afd-contoso")
    
    with Cluster("Monitoring"):
        law = LogAnalyticsWorkspaces("law-contoso-prod")
        appi = ApplicationInsights("appi-contoso")

    # VNet container with all internal resources
    with Cluster("VNet: vnet-contoso-auea-001 (10.10.0.0/16)", graph_attr=vnet_cluster_attr):
        
        # Web Tier (VNet Integrated)
        with Cluster("Web Tier"):
            with Cluster("ASP: asp-contoso-prod", graph_attr=asp_cluster_attr):
                webapp = AppServices("app-frontend-portal")

        # Application Tier (VNet Integrated)
        with Cluster("Application Tier"):
            with Cluster("ASP: asp-contoso-backend", graph_attr=asp_cluster_attr):
                 backend_api = AppServices("app-order-api")
            func_app = FunctionApps("func-order-processor")
            service_bus = ServiceBus("sb-contoso-orders")

        # Data Tier (PaaS Services, VNet Integrated)
        with Cluster("Data Tier"):
            sql_server = SQLServers("sqlsrv-contoso")
            sql_db = SQLDatabases("sqldb-orders")
            storage = StorageAccounts("stcontosodata001")
            keyvault = KeyVaults("kv-contoso-prod")
            sql_server >> sql_db

        # Subnets
        with Cluster("Subnet: snet-frontend (10.10.1.0/24)", graph_attr=frontend_cluster_attr):
            nsg_frontend = NetworkSecurityGroupsClassic("snet-frontend-nsg")
            agw = ApplicationGateway("agw-contoso (WAF)")
        
        with Cluster("Subnet: snet-backend (10.10.2.0/24)", graph_attr=backend_cluster_attr):
            nsg_backend = NetworkSecurityGroupsClassic("snet-backend-nsg")
            # Resources in this subnet are VNet integrated services, not directly placed.
            # This cluster visually represents the subnet boundary.
        
        with Cluster("Subnet: snet-data (10.10.3.0/24)", graph_attr=data_cluster_attr):
            nsg_data = NetworkSecurityGroupsClassic("snet-data-nsg")
            pep_sql = PrivateEndpoint("pep-sql")
            pep_storage = PrivateEndpoint("pep-storage")
            pep_kv = PrivateEndpoint("pep-kv")

        # Firewall
        azfw = Firewall("azfw-contoso")
        route_table = RouteTables("Route Table (Default to FW)")
    
    # Connection flows
    # User traffic flow
    users >> Edge(label="HTTPS") >> afd
    afd >> Edge(label="HTTPS") >> agw
    agw >> Edge(label="HTTPS") >> webapp
    
    # Web app to backend
    webapp >> Edge(label="API Call") >> backend_api
    
    # Backend to data tier via Private Endpoints
    backend_api >> Edge(label="SQL") >> pep_sql >> sql_db
    backend_api >> Edge(label="Storage") >> pep_storage >> storage
    
    # Function app flows
    func_app >> Edge(label="Trigger") >> service_bus
    func_app >> Edge(label="SQL") >> pep_sql
    
    # Key Vault connections via Private Endpoint
    webapp >> Edge(label="Secrets", style="dotted") >> pep_kv >> keyvault
    backend_api >> Edge(label="Secrets", style="dotted") >> pep_kv
    func_app >> Edge(label="Secrets", style="dotted") >> pep_kv
    
    # Outbound traffic to Firewall
    webapp >> Edge(label="Outbound", style="dashed") >> azfw
    backend_api >> Edge(label="Outbound", style="dashed") >> azfw
    func_app >> Edge(label="Outbound", style="dashed") >> azfw
    
    # Monitoring connections
    all_services = [webapp, backend_api, func_app, sql_db, storage, agw, afd, azfw]
    for service in all_services:
        service >> Edge(label="Logs", style="dotted", color="darkgreen") >> law
    
    app_services = [webapp, backend_api, func_app]
    for app in app_services:
        app >> Edge(label="Metrics", style="dotted", color="darkblue") >> appi

print("✓ Diagram definition updated.")

# Convert DOT to Draw.io format
try:
    # Ensure the diagrams directory exists
    import os
    os.makedirs("diagrams", exist_ok=True)
    
    # The Diagram context manager already generates the .dot and .png files
    # when the 'with' block is exited.
    
    print("✓ PNG and DOT files generated in diagrams/")

    subprocess.run([
        "graphviz2drawio", 
        "diagrams/contoso_architecture.dot", 
        "-o", 
        "diagrams/contoso_architecture.drawio"
    ], check=True, capture_output=True, text=True)
    print("✓ Draw.io file generated: diagrams/contoso_architecture.drawio")
except subprocess.CalledProcessError as e:
    print(f"✗ Failed to convert to Draw.io format: {e.stderr}")
except FileNotFoundError:
    print("✗ 'graphviz2drawio' command not found. Please ensure it is installed and in your PATH.")
except Exception as e:
    print(f"An unexpected error occurred: {e}")

print("\nGenerated files:")
print("  - diagrams/contoso_architecture.png")
print("  - diagrams/contoso_architecture.dot")
print("  - diagrams/contoso_architecture.drawio")
