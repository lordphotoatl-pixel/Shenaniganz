import config from './../../config.js';
import Dialog_class from './../../libs/popup.js';

class Help_about_class {

	constructor() {
		this.POP = new Dialog_class();
	}

	//about
	about() {
		var email = 'hello@shenaiganz.com';	
		
		var settings = {
			title: 'About',
			params: [
				{title: "", html: '<img style="width:120px;height:73px;" class="about-logo" alt="" src="images/logo.png" />'},
				{title: "Name:", html: '<span class="about-name">Gloss</span>'},
				{title: "Version:", value: VERSION},
				{title: "Description:", value: "Gloss \u2014 Shenaniganz photo editor."},
				{title: "Author:", value: 'Shenaniganz'},
				{title: "Email:", html: '<a href="mailto:' + email + '">' + email + '</a>'},
				{title: "Based on:", html: 'miniPaint (MIT)'},
				{title: "Website:", html: '<a href="https://shenaiganz.com">shenaiganz.com</a>'},
			],
		};
		this.POP.show(settings);
	}

}

export default Help_about_class;
