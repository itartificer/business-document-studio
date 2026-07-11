# -*- coding: utf-8 -*-
/** @odoo-module **/

import { Component } from "@odoo/owl";

export class ThemeEditor extends Component {
    static template = "business_doc_studio.ThemeEditor";
    static props = {
        theme: { type: Object },
        onChange: { type: Function },
    };

    updateTheme() {
        this.props.onChange(this.props.theme);
    }
}
