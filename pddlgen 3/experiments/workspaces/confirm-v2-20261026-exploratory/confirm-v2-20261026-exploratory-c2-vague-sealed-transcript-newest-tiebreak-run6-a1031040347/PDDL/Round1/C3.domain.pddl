(define (domain blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table - object)
  (:predicates
    (clear ?x1)
    (flagged ?x1)
    (handempty ?x1)
    (heavy ?x1)
    (heavy-capable ?x1)
    (marked ?x1)
    (on ?x1 ?x2)
    (ontable ?x1 ?x2)
    (sealed ?x1)
    (table-full ?x1)
  )

  (:action pickup-regular
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (sealed ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-special
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action putdown
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (not (handempty ?c)) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action unstack-regular
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (not (heavy ?b)) (not (sealed ?b)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?below)) (clear ?below))
  )

  (:action unstack-special
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?below) (heavy-capable ?c) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?below)) (clear ?below))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?below - block)
    :precondition (and (not (handempty ?c)) (clear ?below) (not (marked ?below)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?below) (not (clear ?below)))
  )
)
