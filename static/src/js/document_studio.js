# -*- coding: utf-8 -*-
/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { ThemeEditor } from "./theme_editor";
import { WidgetProperties } from "./widget_properties";

export class DocumentStudio extends Component {
    static template = "business_doc_studio.DocumentStudio";
    static components = { ThemeEditor, WidgetProperties };

    setup() {
        this.actionService = useService("action");
        this.rpc = useService("rpc");
        this.notification = useService("notification");

        // Load ID from action context
        const context = this.props.action.context || {};
        this.templateId = context.active_id || null;

        this.state = useState({
            templateName: "Document Template",
            sidebarTab: "widgets",
            dragOverZone: null,
            activeBlockId: null,
            activeBlock: null,
            showAIModal: false,
            aiFeedback: "",
            layout: {
                header: [],
                body: [],
                footer: []
            },
            theme: {
                name: "Studio Theme",
                font_family: "inter",
                primary_color: "#1E40AF",
                secondary_color: "#6B7280",
                text_color: "#1F2937",
                bg_color: "#FFFFFF",
                border_color: "#E5E7EB",
                spacing: "normal",
                border_style: "solid",
                header_style: "clean",
                footer_style: "basic",
                table_style: "clean",
                table_zebra: true,
                table_header_bg: "#F3F4F6",
                custom_css: ""
            }
        });

        this.loadTemplate();
    }

    async loadTemplate() {
        if (!this.templateId) return;
        try {
            const data = await this.rpc("/web/dataset/call_kw/doc.template/read", {
                model: "doc.template",
                method: "read",
                args: [[this.templateId], ["name", "layout_json", "theme_id", "custom_css"]],
                kwargs: {}
            });

            if (data && data.length > 0) {
                const rec = data[0];
                this.state.templateName = rec.name;
                this.state.layout = JSON.parse(rec.layout_json || "{}");
                
                if (rec.theme_id) {
                    const themeData = await this.rpc("/web/dataset/call_kw/doc.theme/read", {
                        model: "doc.theme",
                        method: "read",
                        args: [[rec.theme_id[0]], []],
                        kwargs: {}
                    });
                    if (themeData && themeData.length > 0) {
                        this.state.theme = themeData[0];
                    }
                }
            }
        } catch (err) {
            this.notification.add("Failed to load template data.", { type: "danger" });
        }
    }

    switchTab(tab) {
        this.state.sidebarTab = tab;
    }

    // Drag and Drop Handlers
    onDragStart(ev, widgetType) {
        ev.dataTransfer.setData("text/plain", widgetType);
        ev.dataTransfer.effectAllowed = "move";
    }

    onDragOver(ev) {
        ev.preventDefault();
        ev.dataTransfer.dropEffect = "move";
        
        // Find which zone we are dragging over
        const zone = ev.target.closest(".studio-zone");
        if (zone) {
            this.state.dragOverZone = zone.dataset.zoneName.toLowerCase().split(" ")[0];
        }
    }

    onDrop(ev, zone) {
        ev.preventDefault();
        this.state.dragOverZone = null;
        const widgetType = ev.dataTransfer.getData("text/plain");
        
        if (widgetType) {
            this.addBlockToZone(zone, widgetType);
        }
    }

    addBlockToZone(zone, type) {
        const id = "block_" + Math.random().toString(36).substr(2, 9);
        const newBlock = {
            id: id,
            type: type,
            label: this.capitalize(type.replace("_", " ")),
            field_path: type === "field" ? "name" : "",
            content: type === "text_block" ? "Enter your text here..." : "",
            align: "left",
            style: { "margin-bottom": "12px" },
            condition: ""
        };

        // If it is a structural layout row, initialize columns
        if (type === "row") {
            newBlock.columns = [
                { width: "6", widgets: [] },
                { width: "6", widgets: [] }
            ];
        }

        if (!this.state.layout[zone]) {
            this.state.layout[zone] = [];
        }
        this.state.layout[zone].push(newBlock);
        
        this.selectBlock(null, newBlock);
        this.notification.add(`Added ${type} widget to ${zone} section.`, { type: "info" });
    }

    selectBlock(ev, block) {
        if (ev) ev.stopPropagation();
        this.state.activeBlockId = block.id;
        this.state.activeBlock = block;
    }

    moveBlock(ev, zone, index, direction) {
        ev.stopPropagation();
        const list = this.state.layout[zone];
        const targetIndex = index + direction;
        
        if (targetIndex >= 0 && targetIndex < list.length) {
            const temp = list[index];
            list[index] = list[targetIndex];
            list[targetIndex] = temp;
        }
    }

    deleteBlock(ev, zone, index) {
        ev.stopPropagation();
        const block = this.state.layout[zone][index];
        if (this.state.activeBlockId === block.id) {
            this.state.activeBlockId = null;
            this.state.activeBlock = null;
        }
        this.state.layout[zone].splice(index, 1);
        this.notification.add("Component removed from canvas.", { type: "warning" });
    }

    onWidgetPropertyChange(updatedBlock) {
        this.state.activeBlock = updatedBlock;
    }

    onThemeChange(updatedTheme) {
        this.state.theme = updatedTheme;
    }

    // Save layouts back to database
    async saveTemplate() {
        if (!this.templateId) return;
        try {
            // 1. Save theme first
            if (this.state.theme.id) {
                await this.rpc("/web/dataset/call_kw/doc.theme/write", {
                    model: "doc.theme",
                    method: "write",
                    args: [[this.state.theme.id], {
                        font_family: this.state.theme.font_family,
                        primary_color: this.state.theme.primary_color,
                        secondary_color: this.state.theme.secondary_color,
                        text_color: this.state.theme.text_color,
                        spacing: this.state.theme.spacing,
                        table_style: this.state.theme.table_style,
                        table_zebra: this.state.theme.table_zebra,
                    }],
                    kwargs: {}
                });
            }

            // 2. Save template
            await this.rpc("/web/dataset/call_kw/doc.template/write", {
                model: "doc.template",
                method: "write",
                args: [[this.templateId], {
                    layout_json: JSON.stringify(this.state.layout)
                }],
                kwargs: {}
            });

            this.notification.add("Design template and theme saved successfully!", { type: "success" });
        } catch (err) {
            this.notification.add("Could not save template data.", { type: "danger" });
        }
    }

    closeStudio() {
        this.actionService.doAction({
            type: "ir.actions.act_window_close"
        });
    }

    // Wizard
    openBrandingWizard() {
        this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "doc.branding.wizard",
            view_mode: "form",
            target: "new"
        });
    }

    // AI Helpers
    toggleAIHelper() {
        this.state.showAIModal = !this.state.showAIModal;
        this.state.aiFeedback = "";
    }

    async runAIOptimizeLayout() {
        this.state.aiFeedback = "Analyzing layout metrics...";
        try {
            const res = await this.rpc("/doc_studio/ai/optimize_layout", {
                layout_json: JSON.stringify(this.state.layout)
            });
            if (res.success) {
                this.state.layout = JSON.parse(res.layout_json);
                this.state.aiFeedback = res.feedback;
                this.notification.add("Grid margins optimized successfully.", { type: "success" });
            }
        } catch (err) {
            this.state.aiFeedback = "Failed to communicate with AI helper.";
        }
    }

    async runAIRecommendColors() {
        this.state.aiFeedback = "Generating branding color palettes...";
        try {
            const res = await this.rpc("/doc_studio/ai/recommend_colors", {
                primary_color: this.state.theme.primary_color
            });
            if (res.success && res.palettes.length > 0) {
                const pal = res.palettes[0];
                this.state.theme.primary_color = pal.primary;
                this.state.theme.secondary_color = pal.secondary;
                this.state.theme.text_color = pal.text;
                this.state.aiFeedback = `Applied Palette: ${pal.name}. Complementary secondary sets contrast ratios correctly.`;
            }
        } catch (err) {
            this.state.aiFeedback = "Failed to fetch color palettes.";
        }
    }

    async runAIGenerateTerms() {
        this.state.aiFeedback = "Generating terms and conditions...";
        try {
            const res = await this.rpc("/doc_studio/ai/generate_terms", {
                company_name: "Our Company",
                purpose: "terms"
            });
            if (res.success) {
                this.state.aiFeedback = "Generated terms. Add a text widget to display them.";
                // Prompt user to copy
                alert("Generated Terms:\n\n" + res.content);
            }
        } catch (err) {
            this.state.aiFeedback = "Failed to generate legal terms.";
        }
    }

    // Import and Export Layout Package
    exportTemplate() {
        window.location.href = `/doc_studio/export_package/${this.templateId}`;
    }

    triggerImportClick() {
        document.getElementById("studio-import-file").click();
    }

    importTemplate(ev) {
        const file = ev.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = async (e) => {
            try {
                const content = e.target.result;
                const res = await this.rpc("/doc_studio/import_package", { file_content: content });
                if (res.success) {
                    this.notification.add(res.message, { type: "success" });
                    this.templateId = res.template_id;
                    this.loadTemplate();
                } else {
                    this.notification.add(res.message, { type: "danger" });
                }
            } catch (err) {
                this.notification.add("Invalid package file.", { type: "danger" });
            }
        };
        reader.readAsText(file);
    }

    capitalize(str) {
        return str.replace(/\b\w/g, c => c.toUpperCase());
    }
}

// Register Client Action in Odoo Action Registry
registry.category("actions").add("business_doc_studio.document_studio", DocumentStudio);
