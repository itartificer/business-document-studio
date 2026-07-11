# -*- coding: utf-8 -*-
/** @odoo-module **/

import { Component } from "@odoo/owl";

export class WidgetProperties extends Component {
    static template = "business_doc_studio.WidgetProperties";
    static props = {
        block: { type: Object },
        onChange: { type: Function },
    };

    updateProperty() {
        this.props.onChange(this.props.block);
    }
}
