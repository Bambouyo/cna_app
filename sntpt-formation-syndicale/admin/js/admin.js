/* SNTPT Formation Syndicale — constructeur de quiz (admin) */
( function ( $ ) {
	'use strict';

	function nouvelleQuestion( question ) {
		question = question || { question: '', options: [ '', '', '', '' ], correct: 0 };
		if ( ! question.options || question.options.length < 2 ) {
			question.options = [ '', '', '', '' ];
		}
		return question;
	}

	function rendreQuestion( $conteneur, question, index ) {
		var $bloc = $( '<div class="sntpt-qb-question"></div>' );
		var groupe = 'sntpt-qb-correct-' + index;

		$bloc.append(
			$( '<h4></h4>' ).append(
				$( '<span></span>' ).text( 'Question ' + ( index + 1 ) ),
				$( '<a href="#" class="sntpt-qb-remove">Supprimer</a>' ).on( 'click', function ( e ) {
					e.preventDefault();
					$bloc.remove();
					synchroniser( $conteneur );
				} )
			)
		);

		var $inputQuestion = $( '<input type="text" placeholder="Intitulé de la question" />' )
			.val( question.question )
			.on( 'input', function () {
				synchroniser( $conteneur );
			} );
		$bloc.append( $inputQuestion );

		question.options.forEach( function ( option, optIndex ) {
			var $ligne = $( '<div class="sntpt-qb-option"></div>' );
			var $radio = $( '<input type="radio">' )
				.attr( 'name', groupe )
				.prop( 'checked', optIndex === question.correct )
				.on( 'change', function () {
					synchroniser( $conteneur );
				} );
			var $inputOption = $( '<input type="text" />' )
				.attr( 'placeholder', 'Réponse ' + ( optIndex + 1 ) )
				.val( option )
				.on( 'input', function () {
					synchroniser( $conteneur );
				} );
			$ligne.append( $radio, $inputOption );
			$bloc.append( $ligne );
		} );

		$bloc.data( 'question', question );
		$conteneur.append( $bloc );
	}

	function synchroniser( $conteneur ) {
		var questions = [];
		$conteneur.find( '.sntpt-qb-question' ).each( function () {
			var $bloc = $( this );
			var texte = $bloc.find( 'input[type="text"]' ).first().val();
			var options = [];
			var correct = 0;
			$bloc.find( '.sntpt-qb-option' ).each( function ( i ) {
				var $opt = $( this );
				options.push( $opt.find( 'input[type="text"]' ).val() );
				if ( $opt.find( 'input[type="radio"]' ).prop( 'checked' ) ) {
					correct = i;
				}
			} );
			if ( texte ) {
				questions.push( { question: texte, options: options, correct: correct } );
			}
		} );
		$( '#sntpt_questions_raw' ).val( JSON.stringify( questions ) );
	}

	$( function () {
		var $conteneur = $( '#sntpt-quiz-builder' );
		if ( ! $conteneur.length ) {
			return;
		}

		var questionsInitiales = [];
		try {
			questionsInitiales = JSON.parse( $conteneur.attr( 'data-questions' ) || '[]' );
		} catch ( e ) {
			questionsInitiales = [];
		}

		questionsInitiales.forEach( function ( q, i ) {
			rendreQuestion( $conteneur, nouvelleQuestion( q ), i );
		} );

		var $ajouter = $( '<button type="button" class="button">+ Ajouter une question</button>' ).on( 'click', function () {
			var index = $conteneur.find( '.sntpt-qb-question' ).length;
			rendreQuestion( $conteneur, nouvelleQuestion(), index );
			synchroniser( $conteneur );
		} );
		$conteneur.after( $ajouter );

		synchroniser( $conteneur );

		$( '#post' ).on( 'submit', function () {
			synchroniser( $conteneur );
		} );
	} );

} )( jQuery );
