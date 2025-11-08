/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, onWillStart, onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

/**
 * Carbon Footprint Dashboard Component
 * 
 * Provides a comprehensive dashboard view for carbon emissions
 * with real-time metrics, charts, and AI-powered insights.
 */
class CarbonDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        
        this.state = useState({
            // Metrics
            totalEmissions: 0,
            scope1Emissions: 0,
            scope2Emissions: 0,
            scope3Emissions: 0,
            monthlyChange: 0,
            
            // Targets
            activeTargets: 0,
            achievedTargets: 0,
            targetProgress: 0,
            
            // Suppliers
            totalSuppliers: 0,
            avgSupplierRating: 0,
            
            // Period
            currentPeriod: 'month',
            
            // Loading state
            isLoading: true,
            
            // Top emitters
            topEmitters: [],
            
            // Recent emissions
            recentEmissions: [],
        });
        
        onWillStart(async () => {
            await this.loadDashboardData();
        });
        
        onMounted(() => {
            this.startAutoRefresh();
        });
    }
    
    /**
     * Load all dashboard data
     */
    async loadDashboardData() {
        this.state.isLoading = true;
        
        try {
            // Load emissions data
            await Promise.all([
                this.loadEmissionsMetrics(),
                this.loadTargetsData(),
                this.loadSuppliersData(),
                this.loadTopEmitters(),
                this.loadRecentEmissions(),
            ]);
        } catch (error) {
            console.error("Failed to load dashboard data:", error);
            this.notification.add(
                "Failed to load dashboard data",
                { type: "danger" }
            );
        } finally {
            this.state.isLoading = false;
        }
    }
    
    /**
     * Load emissions metrics for current period
     */
    async loadEmissionsMetrics() {
        const today = new Date();
        const periodStart = this.getPeriodStart(today, this.state.currentPeriod);
        const periodEnd = today.toISOString().split('T')[0];
        
        // Current period emissions
        const emissions = await this.orm.searchRead(
            "carbon.emission",
            [
                ["date", ">=", periodStart],
                ["date", "<=", periodEnd],
            ],
            ["amount", "scope"]
        );
        
        // Calculate totals by scope
        let total = 0;
        let scope1 = 0;
        let scope2 = 0;
        let scope3 = 0;
        
        emissions.forEach(emission => {
            total += emission.amount;
            if (emission.scope === '1') scope1 += emission.amount;
            if (emission.scope === '2') scope2 += emission.amount;
            if (emission.scope === '3') scope3 += emission.amount;
        });
        
        // Previous period for comparison
        const prevPeriodStart = this.getPeriodStart(
            new Date(today.setMonth(today.getMonth() - 1)),
            this.state.currentPeriod
        );
        const prevPeriodEnd = periodStart;
        
        const prevEmissions = await this.orm.searchRead(
            "carbon.emission",
            [
                ["date", ">=", prevPeriodStart],
                ["date", "<", prevPeriodEnd],
            ],
            ["amount"]
        );
        
        const prevTotal = prevEmissions.reduce((sum, e) => sum + e.amount, 0);
        const change = prevTotal > 0 ? ((total - prevTotal) / prevTotal) * 100 : 0;
        
        // Update state
        this.state.totalEmissions = Math.round(total * 100) / 100;
        this.state.scope1Emissions = Math.round(scope1 * 100) / 100;
        this.state.scope2Emissions = Math.round(scope2 * 100) / 100;
        this.state.scope3Emissions = Math.round(scope3 * 100) / 100;
        this.state.monthlyChange = Math.round(change * 10) / 10;
    }
    
    /**
     * Load targets data
     */
    async loadTargetsData() {
        const targets = await this.orm.searchRead(
            "carbon.target",
            [],
            ["status", "progress_percentage"]
        );
        
        const active = targets.filter(t => t.status === 'active').length;
        const achieved = targets.filter(t => t.status === 'achieved').length;
        
        const avgProgress = active > 0
            ? targets
                .filter(t => t.status === 'active')
                .reduce((sum, t) => sum + t.progress_percentage, 0) / active
            : 0;
        
        this.state.activeTargets = active;
        this.state.achievedTargets = achieved;
        this.state.targetProgress = Math.round(avgProgress * 10) / 10;
    }
    
    /**
     * Load suppliers data
     */
    async loadSuppliersData() {
        const suppliers = await this.orm.searchRead(
            "sustainability.supplier.rating",
            [],
            ["overall_score"]
        );
        
        const avgRating = suppliers.length > 0
            ? suppliers.reduce((sum, s) => sum + s.overall_score, 0) / suppliers.length
            : 0;
        
        this.state.totalSuppliers = suppliers.length;
        this.state.avgSupplierRating = Math.round(avgRating * 10) / 10;
    }
    
    /**
     * Load top emission sources
     */
    async loadTopEmitters() {
        const emissions = await this.orm.searchRead(
            "carbon.emission",
            [],
            ["emission_type", "amount"],
            { limit: 100 }
        );
        
        // Group by type
        const byType = {};
        emissions.forEach(emission => {
            if (!byType[emission.emission_type]) {
                byType[emission.emission_type] = 0;
            }
            byType[emission.emission_type] += emission.amount;
        });
        
        // Sort and get top 5
        const sorted = Object.entries(byType)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 5)
            .map(([type, amount]) => ({
                type: this.getEmissionTypeLabel(type),
                amount: Math.round(amount * 100) / 100,
            }));
        
        this.state.topEmitters = sorted;
    }
    
    /**
     * Load recent emissions
     */
    async loadRecentEmissions() {
        const emissions = await this.orm.searchRead(
            "carbon.emission",
            [],
            ["name", "date", "emission_type", "amount", "scope"],
            {
                order: "date desc",
                limit: 10,
            }
        );
        
        this.state.recentEmissions = emissions.map(e => ({
            ...e,
            typeLabel: this.getEmissionTypeLabel(e.emission_type),
            scopeLabel: this.getScopeLabel(e.scope),
        }));
    }
    
    /**
     * Get period start date
     */
    getPeriodStart(date, period) {
        const d = new Date(date);
        
        if (period === 'week') {
            d.setDate(d.getDate() - 7);
        } else if (period === 'month') {
            d.setMonth(d.getMonth() - 1);
        } else if (period === 'quarter') {
            d.setMonth(d.getMonth() - 3);
        } else if (period === 'year') {
            d.setFullYear(d.getFullYear() - 1);
        }
        
        return d.toISOString().split('T')[0];
    }
    
    /**
     * Get emission type label
     */
    getEmissionTypeLabel(type) {
        const labels = {
            'electricity': 'Electricity',
            'natural_gas': 'Natural Gas',
            'fuel_diesel': 'Diesel Fuel',
            'fuel_petrol': 'Petrol/Gasoline',
            'transport': 'Transportation',
            'waste': 'Waste',
            'water': 'Water',
            'other': 'Other',
        };
        return labels[type] || type;
    }
    
    /**
     * Get scope label
     */
    getScopeLabel(scope) {
        const labels = {
            '1': 'Scope 1',
            '2': 'Scope 2',
            '3': 'Scope 3',
        };
        return labels[scope] || scope;
    }
    
    /**
     * Change dashboard period
     */
    async changePeriod(period) {
        this.state.currentPeriod = period;
        await this.loadEmissionsMetrics();
        await this.loadTopEmitters();
    }
    
    /**
     * Refresh dashboard data
     */
    async refreshDashboard() {
        this.notification.add("Refreshing dashboard...", { type: "info" });
        await this.loadDashboardData();
        this.notification.add("Dashboard refreshed", { type: "success" });
    }
    
    /**
     * Auto-refresh every 5 minutes
     */
    startAutoRefresh() {
        setInterval(() => {
            this.loadDashboardData();
        }, 5 * 60 * 1000); // 5 minutes
    }
    
    /**
     * Navigate to emissions view
     */
    viewAllEmissions() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'All Emissions',
            res_model: 'carbon.emission',
            views: [[false, 'list'], [false, 'form']],
            target: 'current',
        });
    }
    
    /**
     * Navigate to targets view
     */
    viewAllTargets() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Reduction Targets',
            res_model: 'carbon.target',
            views: [[false, 'kanban'], [false, 'form']],
            target: 'current',
        });
    }
    
    /**
     * Navigate to suppliers view
     */
    viewAllSuppliers() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Supplier Ratings',
            res_model: 'sustainability.supplier.rating',
            views: [[false, 'kanban'], [false, 'form']],
            target: 'current',
        });
    }
    
    /**
     * Open AI Assistant
     */
    openAIAssistant() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Ask AI Assistant',
            res_model: 'ai.query.wizard',
            views: [[false, 'form']],
            target: 'new',
        });
    }
    
    /**
     * Create new emission
     */
    createEmission() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'New Emission',
            res_model: 'carbon.emission',
            views: [[false, 'form']],
            target: 'current',
        });
    }
    
    /**
     * Get trend icon
     */
    getTrendIcon(change) {
        if (change > 0) return '▲';
        if (change < 0) return '▼';
        return '●';
    }
    
    /**
     * Get trend class
     */
    getTrendClass(change) {
        if (change > 0) return 'carbon_trend_up';
        if (change < 0) return 'carbon_trend_down';
        return 'carbon_trend_neutral';
    }
}

// Template for the dashboard
CarbonDashboard.template = "carbon_footprint.Dashboard";

// Register the dashboard as an action
registry.category("actions").add("carbon_dashboard_action", CarbonDashboard);

/**
 * Chart Widget for Emission Trends
 */
class EmissionTrendChart extends Component {
    setup() {
        this.orm = useService("orm");
        this.state = useState({
            chartData: [],
            isLoading: true,
        });
        
        onWillStart(async () => {
            await this.loadChartData();
        });
        
        onMounted(() => {
            this.renderChart();
        });
    }
    
    async loadChartData() {
        const emissions = await this.orm.searchRead(
            "carbon.emission",
            [
                ["date", ">=", this.getDateMonthsAgo(6)],
            ],
            ["date", "amount", "scope"]
        );
        
        // Group by month and scope
        const byMonth = {};
        
        emissions.forEach(emission => {
            const month = emission.date.substring(0, 7); // YYYY-MM
            
            if (!byMonth[month]) {
                byMonth[month] = { scope1: 0, scope2: 0, scope3: 0 };
            }
            
            if (emission.scope === '1') byMonth[month].scope1 += emission.amount;
            if (emission.scope === '2') byMonth[month].scope2 += emission.amount;
            if (emission.scope === '3') byMonth[month].scope3 += emission.amount;
        });
        
        // Convert to array
        this.state.chartData = Object.entries(byMonth)
            .sort((a, b) => a[0].localeCompare(b[0]))
            .map(([month, data]) => ({
                month,
                ...data,
            }));
        
        this.state.isLoading = false;
    }
    
    getDateMonthsAgo(months) {
        const date = new Date();
        date.setMonth(date.getMonth() - months);
        return date.toISOString().split('T')[0];
    }
    
    renderChart() {
        // Chart rendering would use Chart.js or similar
        // This is a placeholder for the actual chart rendering
        console.log("Chart data ready:", this.state.chartData);
    }
}

EmissionTrendChart.template = "carbon_footprint.EmissionTrendChart";

/**
 * Quick Action Buttons Component
 */
class QuickActions extends Component {
    setup() {
        this.action = useService("action");
    }
    
    createEmission() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'New Emission Record',
            res_model: 'carbon.emission',
            views: [[false, 'form']],
            target: 'current',
            context: {
                default_date: new Date().toISOString().split('T')[0],
            },
        });
    }
    
    createTarget() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'New Reduction Target',
            res_model: 'carbon.target',
            views: [[false, 'form']],
            target: 'current',
        });
    }
    
    generateReport() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'Generate Report',
            res_model: 'carbon.report',
            views: [[false, 'form']],
            target: 'current',
            context: {
                default_report_type: 'monthly',
            },
        });
    }
    
    openAI() {
        this.action.doAction({
            type: 'ir.actions.act_window',
            name: 'AI Assistant',
            res_model: 'ai.query.wizard',
            views: [[false, 'form']],
            target: 'new',
        });
    }
}

QuickActions.template = "carbon_footprint.QuickActions";

// Export components
export { CarbonDashboard, EmissionTrendChart, QuickActions };

// Register components in registry
registry.category("actions").add("carbon_dashboard", CarbonDashboard);

// Log successful load
console.log("✓ Carbon Footprint Management Dashboard loaded successfully");
console.log("  - Dashboard component registered");
console.log("  - Chart widgets ready");
console.log("  - Quick actions available");