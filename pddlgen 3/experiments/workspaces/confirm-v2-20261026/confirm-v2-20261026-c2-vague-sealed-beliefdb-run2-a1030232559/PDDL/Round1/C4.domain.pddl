(define (domain crane-blocks-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x1 - object)
    (flagged ?x1 - object)
    (handempty ?x1 - object)
    (heavy ?x1 - object)
    (heavy-capable ?x1 - object)
    (marked ?x1 - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action unseal-block
    :parameters (?c - crane ?b - block)
    :precondition (and (handempty ?c) (clear ?b) (sealed ?b))
    :effect (and (not (sealed ?b)))
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (heavy ?b)) (not (flagged ?t)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (ontable ?b ?t) (clear ?b) (heavy ?b) (not (flagged ?t)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (on ?b ?under) (clear ?b) (not (heavy ?b)) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (on ?b ?under) (clear ?b) (heavy ?b) (not (sealed ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (on ?b ?under)) (clear ?under))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (on ?b ?under) (not (clear ?under)) (clear ?b))
  )
)
